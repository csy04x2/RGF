import copy
import pytest

from scripts.deploy_image import runtime_configuration


def service():
    return {
        'metadata': {'annotations': {'run.googleapis.com/maxScale': '1'}},
        'spec': {
            'template': {
                'metadata': {'name': 'old-revision', 'labels': {'client.knative.dev/nonce': 'old-nonce', 'custom': 'preserved'}, 'annotations': {
                    'run.googleapis.com/client-version': 'old',
                    'run.googleapis.com/cloudsql-instances': 'project:us-east1:database'}},
                'spec': {'serviceAccountName': 'runtime@example.com', 'timeoutSeconds': 1800,
                         'containers': [{'image': 'old-image', 'resources': {'limits': {'memory': '512Mi', 'cpu': '1'}},
                                         'env': [{'name': 'DATABASE_URL', 'valueFrom': {'secretKeyRef': {'name': 'db', 'key': 'latest'}}}],
                                         'volumeMounts': [{'name': 'uploads', 'mountPath': '/app/uploads'}]}],
                         'volumes': [{'name': 'uploads', 'csi': {'volumeAttributes': {'bucketName': 'existing-bucket'}}}]}}
        },
        'status': {'url': 'https://existing.run.app'},
    }


def test_image_and_gcloud_metadata_are_the_only_ignored_revision_changes():
    before = service()
    after = copy.deepcopy(before)
    after['spec']['template']['metadata']['name'] = 'new-revision'
    after['spec']['template']['metadata']['labels']['client.knative.dev/nonce'] = 'new-nonce'
    after['spec']['template']['metadata']['annotations']['run.googleapis.com/client-version'] = 'new'
    after['spec']['template']['spec']['containers'][0]['image'] = 'new-image'
    assert runtime_configuration(before) == runtime_configuration(after)


@pytest.mark.parametrize('change', ['secret', 'memory', 'database', 'account', 'bucket', 'url', 'scale', 'custom-label'])
def test_configuration_comparison_detects_runtime_changes(change):
    before = service()
    after = copy.deepcopy(before)
    container = after['spec']['template']['spec']['containers'][0]
    if change == 'secret':
        container['env'][0]['valueFrom']['secretKeyRef']['name'] = 'other-secret'
    elif change == 'memory':
        container['resources']['limits']['memory'] = '1Gi'
    elif change == 'database':
        after['spec']['template']['metadata']['annotations']['run.googleapis.com/cloudsql-instances'] = 'other-db'
    elif change == 'account':
        after['spec']['template']['spec']['serviceAccountName'] = 'other@example.com'
    elif change == 'bucket':
        after['spec']['template']['spec']['volumes'][0]['csi']['volumeAttributes']['bucketName'] = 'other-bucket'
    elif change == 'url':
        after['status']['url'] = 'https://other.run.app'
    elif change == 'scale':
        after['metadata']['annotations']['run.googleapis.com/maxScale'] = '2'
    else:
        after['spec']['template']['metadata']['labels']['custom'] = 'changed'
    assert runtime_configuration(before) != runtime_configuration(after)
