"""Update only an existing Cloud Run image and verify runtime settings are intact."""
import argparse
import copy
import json
import subprocess


def runtime_configuration(service):
    config = copy.deepcopy(service['spec'])
    template = config['template']
    template.setdefault('metadata', {}).pop('name', None)
    template['metadata'].get('labels', {}).pop('client.knative.dev/nonce', None)
    annotations = template['metadata'].get('annotations', {})
    for key in ('run.googleapis.com/client-name', 'run.googleapis.com/client-version'):
        annotations.pop(key, None)
    template['spec']['containers'][0].pop('image', None)
    service_annotations = copy.deepcopy(service['metadata'].get('annotations', {}))
    for key in list(service_annotations):
        if key in ('run.googleapis.com/client-name', 'run.googleapis.com/client-version',
                   'run.googleapis.com/operation-id', 'run.googleapis.com/urls') or key.startswith('serving.knative.dev/'):
            service_annotations.pop(key)
    return {'spec': config, 'annotations': service_annotations, 'url': service['status']['url']}


def gcloud(*args):
    result = subprocess.run(['gcloud', *args, '--quiet', '--format=json'],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def deploy(project, region, service, image):
    scope = ['--project=' + project, '--region=' + region]
    before = gcloud('run', 'services', 'describe', service, *scope)
    # Resolve the pushed tag to an immutable digest. No runtime secret is read.
    artifact = gcloud('artifacts', 'docker', 'images', 'describe', image, '--project=' + project)
    digest = artifact['image_summary']['digest']
    immutable_image = image.rsplit(':', 1)[0] + '@' + digest
    gcloud('run', 'services', 'update', service, '--image=' + immutable_image, *scope)
    after = gcloud('run', 'services', 'describe', service, *scope)
    if runtime_configuration(before) != runtime_configuration(after):
        raise RuntimeError('Cloud Run runtime configuration changed; inspect the revision before further deployment')
    if not any(item['type'] == 'Ready' and item['status'] == 'True' for item in after['status']['conditions']):
        raise RuntimeError('Cloud Run service is not Ready')
    if after['spec']['template']['spec']['containers'][0]['image'] != immutable_image:
        raise RuntimeError('Cloud Run image does not match the built digest')
    print(json.dumps({'service': service, 'url': after['status']['url'],
                      'revision': after['status']['latestReadyRevisionName'],
                      'image': immutable_image, 'runtime_configuration_preserved': True}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project', 'region', 'service', 'image'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    deploy(args.project, args.region, args.service, args.image)
