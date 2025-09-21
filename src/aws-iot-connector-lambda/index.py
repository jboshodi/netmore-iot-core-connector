import boto3
import botocore
import json
import logging
import requests
import sys
import traceback
from crhelper import CfnResource
from contextlib import suppress
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


helper = CfnResource()
session = boto3.Session()

iot = session.client('iot')

ssm_prefix = '3p_aws_iot'

amazon_root_ca = '''-----BEGIN CERTIFICATE-----
MIIDQTCCAimgAwIBAgITBmyfz5m/jAo54vB4ikPmljZbyjANBgkqhkiG9w0BAQsF
ADA5MQswCQYDVQQGEwJVUzEPMA0GA1UEChMGQW1hem9uMRkwFwYDVQQDExBBbWF6
b24gUm9vdCBDQSAxMB4XDTE1MDUyNjAwMDAwMFoXDTM4MDExNzAwMDAwMFowOTEL
MAkGA1UEBhMCVVMxDzANBgNVBAoTBkFtYXpvbjEZMBcGA1UEAxMQQW1hem9uIFJv
b3QgQ0EgMTCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEBALJ4gHHKeNXj
ca9HgFB0fW7Y14h29Jlo91ghYPl0hAEvrAIthtOgQ3pOsqTQNroBvo3bSMgHFzZM
9O6II8c+6zf1tRn4SWiw3te5djgdYZ6k/oI2peVKVuRF4fn9tBb6dNqcmzU5L/qw
IFAGbHrQgLKm+a/sRxmPUDgH3KKHOVj4utWp+UhnMJbulHheb4mjUcAwhmahRWa6
VOujw5H5SNz/0egwLX0tdHA114gk957EWW67c4cX8jJGKLhD+rcdqsq08p8kDi1L
93FcXmn/6pUCyziKrlA4b9v7LWIbxcceVOF34GfID5yHI9Y/QCB/IIDEgEw+OyQm
jgSubJrIqg0CAwEAAaNCMEAwDwYDVR0TAQH/BAUwAwEB/zAOBgNVHQ8BAf8EBAMC
AYYwHQYDVR0OBBYEFIQYzIU07LwMlJQuCFmcx7IQTgoIMA0GCSqGSIb3DQEBCwUA
A4IBAQCY8jdaQZChGsV2USggNiMOruYou6r4lK5IpDB/G/wkjUu0yKGX9rbxenDI
U5PMCCjjmCXPI6T53iHTfIUJrU6adTrCC2qJeHZERxhlbI1Bjjt/msv0tadQ1wUs
N+gDS63pYaACbvXy8MWy7Vu33PqUXHeeE6V/Uq2V8viTO96LXFvKWlJbYK8U90vv
o/ufQJVtMVT8QtPHRh8jrdkPSHCa2XV4cdFyQzR1bldZwgJcJmApzyMZFo6IQ6XU
5MsI+yMRQ+hDKXJioaldXgjUkK642M4UwtBV8ob2xJNDd2ZhwLnoQdeXeGADbkpy
rqXRfboQnoZsG4q5WTP468SQvvG5
-----END CERTIFICATE-----'''


@helper.create
def create(event, _):
    try:
        cert = iot.create_keys_and_certificate(setAsActive=True)
        iot.attach_principal_policy(
            policyName=event['ResourceProperties']['PolicyName'],
            principal=cert['certificateArn'])

        ats = iot.describe_endpoint(endpointType='iot:Data-ATS')
        print(ats['endpointAddress'])
        host = event['ResourceProperties']['Host']
        token = event['ResourceProperties']['Token']
        appid = event['ResourceProperties']['App']
        path = '/topics/3p/lorawan'
        query_str = 'qos=1&Platform=APN/1+3p,${deveui|none},v1.0'

        push_notif = [
            'payloads_ul',
            'payloads_ul_early',
            'payloads_dl',
            'status',
            'location',
            'nodeinfo',
            'joininfo',
            'multicast',
            'appchange'
        ]

        app_tags = {
            'http_push_method_all': "POST",
            'http_push_path_payloads_ul': '/${deveui}/uplink?%s' % query_str,
            'http_push_path_payloads_ul_early': '/${deveui}/uplink_early?%s' % query_str,
            'http_push_path_payloads_dl': '/${deveui}/downlink/status?%s' % query_str,
            'http_push_path_appchange': '/appchange',
            'http_push_path_location': '/${deveui}/location?%s' % query_str,
            'http_push_path_status': '/${deveui}/status?%s' % query_str,
            'http_push_path_nodeinfo': '/${deveui}/nodeinfo?%s' % query_str,
            'http_push_path_joininfo': '/${deveui}/joininfo?%s' % query_str
        }

        aws_app_pl = {
            'accountid': f'{appid}-{session.region_name}',
            'administrator': True,
            'host': 'https://%s' % ats['endpointAddress'],
            'port': 8443,
            'path_prefix': path,
            'push_subscription': ','.join(push_notif),
            'data_format': 'hex',
            'push_auth_cert': '@hide %s' % cert['certificatePem'],
            'push_auth_key': '@hide %s' % cert['keyPair']['PrivateKey'],
            'push_auth_ca': f'@hide {amazon_root_ca}',
            'enabled': True,
            'can_register': True,
            'tags': app_tags,
            'can_create_device_profile': True,
            'can_inspect_device_profile': True,
            'can_list_device_profile': True
        }

        #res = requests.post(
            #'%s/rest/applications' % host,
            #json=aws_app_pl,
            #headers={'Authorization': 'Bearer %s' % token})

        #res.raise_for_status()
        #print(res.text)

        #app_creds = res.json()

        aws_app_info = json.dumps({
            'host': host,
            'accountid': 123456789,
            'app_uuid': 'app_uuid',
            'password': 'pwd'
        })

        ssm = session.client("ssm")

        ssm.put_parameter(
            Name='/%s/awsAppRef' % ssm_prefix,
            Description='AWS application sub-account info',
            Value=aws_app_info,
            Overwrite=True,
            Type='SecureString'
        )

        lorawan_thing_types_handler(iot, 'create_thing_types')

        # aws_lambda = session.client('lambda')

        # res = aws_lambda.list_functions()

        # for fn in res['Functions']:
        #     print('Debug: ' + fn['FunctionName'])
        #     aws_lambda.update_function_configuration(
        #        FunctionName=fn['FunctionName'],
        #        Environment={'Variables': {'awsAppRef': aws_app_info}}
        #    )

        devs = event['ResourceProperties']['Nodes']
        devs = [d.strip() for d in devs.split(',') if devs]

        for deveui in devs:
            res = requests.put(
                f'{host}/rest/nodes/{deveui}',
                json={'applications': f'+{app_creds["accountid"]}'},
                headers={'Authorization': f'Bearer {token}'}
            )

    except Exception as e:
        e_type, e_value, e_traceback = sys.exc_info()
        stack_trace = traceback.format_exception(e_type, e_value, e_traceback)
        err_msg = json.dumps({
            'errorType': e_type.__name__,
            'errorMessage': str(e_value),
            'stackTrace': stack_trace
        })
        logger.error(err_msg)
        raise


@helper.update
def update(event, context):
    print('To be implemented ...')


@helper.delete
def delete(event, context):
    try:
        policy_name = event['ResourceProperties']['PolicyName']

        res = iot.list_targets_for_policy(policyName=policy_name)

        for target in res['targets']:
            cert_id = target.split("/")[1]
            iot.detach_principal_policy(
                policyName=policy_name,
                principal=target)
            iot.update_certificate(certificateId=cert_id, newStatus="INACTIVE")
            iot.delete_certificate(certificateId=cert_id)

        res = iot.list_policy_versions(policyName=policy_name)

        for policy_version in res['policyVersions']:
            if not policy_version['isDefaultVersion']:
                iot.delete_policy_version(
                    policyName=policy_name,
                    policyVersionId=policy_version['versionId'])

        iot.delete_policy(policyName=policy_name)

        ssm = session.client('ssm')

        res = ssm.get_parameter(
            Name='/%s/awsAppRef' % ssm_prefix,
            WithDecryption=True
        )

        app = json.loads(res['Parameter']['Value'])

        ssm.delete_parameter(Name='/%s/awsAppRef' % ssm_prefix)

        res = requests.delete(
            f'{app["host"]}/rest/applications/{app["accountid"]}',
            auth=(app['app_uuid'], app['password']))

        lorawan_thing_types_handler(iot, 'deprecate_thing_types')

    except Exception as e:
        e_type, e_value, e_traceback = sys.exc_info()
        stack_trace = traceback.format_exception(e_type, e_value, e_traceback)
        err_msg = json.dumps({
            'errorType': e_type.__name__,
            'errorMessage': str(e_value),
            'stackTrace': stack_trace
        })
        logger.error(err_msg)


def handler(event, context):
    helper(event, context)


# Move to helpers.py
def lorawan_thing_types_handler(client, request, thing_types=None):

    valid_requests = [
        'create_thing_types',
        'deprecate_thing_types',
        'delete_thing_types'
    ]

    if thing_types is None:
        thing_types = [
            {
                'thingTypeName': '3p-lorawan-device',
                'thingTypeProperties': {
                    'thingTypeDescription': 'LoRaWAN Device',
                    'searchableAttributes': [
                        'devAddress',
                        'devEUI',
                    ]
                }
            },
            {
                'thingTypeName': '3p-lorawan-gateway',
                'thingTypeProperties': {
                    'thingTypeDescription': 'LoRaWAN Gateway',
                    'searchableAttributes': [
                        'gwId'
                    ]
                }
            }
        ]

    for thing_type in thing_types:

        thing_type_name = thing_type["thingTypeName"]

        if request.lower() == 'create_thing_types':
            try:
                client.create_thing_type(**thing_type)
                logger.info(f'Created ThingType: {thing_type_name}')
            except client.exceptions.ResourceAlreadyExistsException as e:
                logger.info(f'Undeprecating Thing Type {thing_type_name}')
                client.deprecate_thing_type(
                    thingTypeName=thing_type["thingTypeName"],
                    undoDeprecate=True
                )

        elif request.lower() == 'deprecate_thing_types':
            try:
                client.deprecate_thing_type(thingTypeName=thing_type_name)
                logger.info(f'Deprecating Thing Type {thing_type_name}.')
            except client.exceptions.ResourceNotFoundException as e:
                logger.error(f'Thing Type {thing_type_name} not found.')

        elif request.lower() == 'delete_thing_types':
            try:
                client.delete_thing_type(thingTypeName=thing_type_name)
                logger.info(f'Deleting Thing Type {thing_type_name}')
            except client.exceptions.InvalidRequestException as e:
                logger.error(f'Cannot delete Thing Type {thing_type_name}.')

        else:
            raise InvalidRequestError(
                f'Invalid request: {request}. Valid requests: {", ".join(valid_requests)}.')


class InvalidRequestError(Exception):
    """ Raised when the chosen operation is not supported. """
    def __init__(self, content):
        super(InvalidRequestError, self).__init__(content)
