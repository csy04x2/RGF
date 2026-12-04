"""Authenticated Cloud Tasks dispatch; local and Railway retain BackgroundTasks."""
import json
import os
from pathlib import Path

from fastapi import HTTPException
from pydantic import BaseModel, Field

from .database import get_connection

TASK_PATH = '/internal/analysis-task'


class AnalysisTask(BaseModel):
    run_id: int = Field(gt=0, le=2147483647)


def validate_task_config():
    if not os.getenv('K_SERVICE') and not os.getenv('RGF_TASKS_QUEUE'):
        return
    if not all(os.getenv(key) for key in ('RGF_TASKS_QUEUE', 'RGF_TASK_SERVICE_ACCOUNT', 'RGF_PUBLIC_URL')):
        raise RuntimeError('Cloud Tasks configuration is incomplete')


def enqueue_analysis(run_id):
    from google.cloud import tasks_v2
    from google.api_core.exceptions import AlreadyExists
    validate_task_config()
    queue = os.environ['RGF_TASKS_QUEUE']
    public_url = os.environ['RGF_PUBLIC_URL'].rstrip('/')
    client = tasks_v2.CloudTasksClient()
    task = {
        'name': queue + '/tasks/analysis-' + str(run_id),
        'http_request': {
            'http_method': tasks_v2.HttpMethod.POST,
            'url': public_url + TASK_PATH,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'run_id': run_id}).encode(),
            'oidc_token': {
                'service_account_email': os.environ['RGF_TASK_SERVICE_ACCOUNT'],
                'audience': public_url,
            },
        },
        'dispatch_deadline': {'seconds': 1800},
    }
    try:
        client.create_task(parent=queue, task=task)
    except AlreadyExists:
        pass  # A retried enqueue must not schedule a second paid AI analysis.


def verify_task_request(authorization):
    if not authorization.startswith('Bearer ') or not os.getenv('RGF_TASK_SERVICE_ACCOUNT') or not os.getenv('RGF_PUBLIC_URL'):
        raise HTTPException(401, 'Task authentication required')
    from google.oauth2 import id_token
    from google.auth.transport.requests import Request
    try:
        claims = id_token.verify_oauth2_token(authorization[7:], Request(), os.environ['RGF_PUBLIC_URL'].rstrip('/'))
        if claims.get('email') != os.environ['RGF_TASK_SERVICE_ACCOUNT'] or claims.get('email_verified') is not True:
            raise ValueError('Unexpected task identity')
    except Exception:
        raise HTTPException(401, 'Invalid task identity') from None


def execute_queued_analysis(run_id, upload_dir):
    from .analysis_jobs import run_analysis_job
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            # A session lock prevents duplicate deliveries from running AI twice.
            cursor.execute('SELECT pg_try_advisory_lock(5392198, %s) AS acquired', (run_id,))
            if not cursor.fetchone()['acquired']:
                raise HTTPException(503, 'Analysis is already running')
            cursor.execute('SELECT ar.status, ar.source_document_id, sd.file_path FROM analysis_runs ar JOIN source_documents sd ON sd.id = ar.source_document_id WHERE ar.id = %s', (run_id,))
            row = cursor.fetchone()
            if row is None or row['status'] in ('COMPLETED', 'FAILED'):
                connection.commit()
                return {'status': 'acknowledged'}
            path = Path(row['file_path']).resolve()
            if not path.is_relative_to(Path(upload_dir).resolve()) or not path.is_file():
                raise HTTPException(503, 'Analysis PDF is unavailable')
            if row['status'] == 'RUNNING':
                # Recover only a never-completed run after its old worker died.
                # Published/completed analyses and journalist reviews are untouched.
                cursor.execute('DELETE FROM article_ideas WHERE analysis_run_id = %s', (run_id,))
                cursor.execute("UPDATE analysis_runs SET status = 'PENDING' WHERE id = %s", (run_id,))
        connection.commit()
        run_analysis_job(run_id, row['source_document_id'], str(path))
        with connection.cursor() as cursor:
            cursor.execute('SELECT status FROM analysis_runs WHERE id = %s', (run_id,))
            result = cursor.fetchone()
        if result and result['status'] not in ('COMPLETED', 'FAILED'):
            raise HTTPException(503, 'Analysis status was not persisted')
        return {'status': 'acknowledged'}
    finally:
        connection.close()  # Also releases the session advisory lock.
