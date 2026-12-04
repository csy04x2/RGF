from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import cloud_tasks, web


@pytest.fixture
def task_config(monkeypatch):
    monkeypatch.setenv('RGF_TASKS_QUEUE', 'projects/example/locations/us-east1/queues/analysis')
    monkeypatch.setenv('RGF_TASK_SERVICE_ACCOUNT', 'worker@example.iam.gserviceaccount.com')
    monkeypatch.setenv('RGF_PUBLIC_URL', 'https://example.run.app')


def test_worker_rejects_browser_password_and_forged_task_headers(monkeypatch):
    monkeypatch.setenv('RGF_ACCESS_PASSWORD', 'test-password')
    response = TestClient(web.app).post(cloud_tasks.TASK_PATH, json={'run_id': 4},
        auth=('rgf', 'test-password'), headers={'X-CloudTasks-TaskName': 'forged'})
    assert response.status_code == 401


def test_task_token_requires_expected_verified_identity(task_config, monkeypatch):
    from google.oauth2 import id_token
    verify = MagicMock(return_value={'email': 'other@example.com', 'email_verified': True})
    monkeypatch.setattr(id_token, 'verify_oauth2_token', verify)
    with pytest.raises(HTTPException):
        cloud_tasks.verify_task_request('Bearer test-only-token')
    verify.assert_called_once()
    assert verify.call_args.args[2] == 'https://example.run.app'
    verify.return_value = {'email': 'worker@example.iam.gserviceaccount.com', 'email_verified': True}
    cloud_tasks.verify_task_request('Bearer test-only-token')


def test_enqueue_has_stable_id_oidc_and_long_request(task_config, monkeypatch):
    import json
    from google.cloud import tasks_v2
    from google.api_core.exceptions import AlreadyExists
    client = MagicMock()
    monkeypatch.setattr(tasks_v2, 'CloudTasksClient', lambda: client)
    cloud_tasks.enqueue_analysis(7)
    task = client.create_task.call_args.kwargs['task']
    assert task['name'].endswith('/tasks/analysis-7')
    assert json.loads(task['http_request']['body']) == {'run_id': 7}
    assert task['http_request']['oidc_token']['audience'] == 'https://example.run.app'
    assert task['dispatch_deadline']['seconds'] == 1800
    client.create_task.side_effect = AlreadyExists('already queued')
    cloud_tasks.enqueue_analysis(7)


def test_cloud_run_never_silently_falls_back_to_background_tasks(monkeypatch):
    monkeypatch.setenv('K_SERVICE', 'rgf')
    monkeypatch.delenv('RGF_TASKS_QUEUE', raising=False)
    with pytest.raises(RuntimeError, match='incomplete'):
        cloud_tasks.validate_task_config()


@pytest.mark.parametrize('status', ['COMPLETED', 'FAILED'])
def test_redelivery_does_not_repeat_terminal_analysis(status, monkeypatch, tmp_path):
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = [{'acquired': True}, {'status': status}]
    monkeypatch.setattr(cloud_tasks, 'get_connection', lambda: connection)
    job = MagicMock()
    monkeypatch.setattr('app.analysis_jobs.run_analysis_job', job)
    assert cloud_tasks.execute_queued_analysis(7, tmp_path) == {'status': 'acknowledged'}
    job.assert_not_called()
    connection.close.assert_called_once()


def test_retried_worker_recovers_unfinished_run_under_lock(monkeypatch, tmp_path):
    pdf = tmp_path / 'document.pdf'
    pdf.write_bytes(b'%PDF-test')
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = [{'acquired': True}, {'status': 'RUNNING', 'source_document_id': 3, 'file_path': str(pdf)}, {'status': 'COMPLETED'}]
    monkeypatch.setattr(cloud_tasks, 'get_connection', lambda: connection)
    job = MagicMock()
    monkeypatch.setattr('app.analysis_jobs.run_analysis_job', job)
    cloud_tasks.execute_queued_analysis(7, tmp_path)
    job.assert_called_once_with(7, 3, str(pdf.resolve()))
    assert any('DELETE FROM article_ideas' in call.args[0] for call in cursor.execute.call_args_list)
    connection.close.assert_called_once()


def test_duplicate_active_worker_is_retried_without_ai(monkeypatch, tmp_path):
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value.fetchone.return_value = {'acquired': False}
    monkeypatch.setattr(cloud_tasks, 'get_connection', lambda: connection)
    with pytest.raises(HTTPException) as error:
        cloud_tasks.execute_queued_analysis(7, tmp_path)
    assert error.value.status_code == 503
    connection.close.assert_called_once()
