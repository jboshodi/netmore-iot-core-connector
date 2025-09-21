import boto3
import json
import logging
import requests
import sys
import traceback


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

required_keys = 'deveui data port'.split()

# Initialize boto3 client at global scope for connection reuse
ssm = boto3.client('ssm')

# Initialize app_info at global scope for reuse across invocations
app_info = None

def handler(event, context):

    ''' Send donwlink message to device '''
    try:
        global app_info

        logger.info(f'Received event: {event}')

        if not all(key in event for key in required_keys):
            raise MissingRequiredParamsException()

        deveui = event['deveui']
        port = event['port']
        conf = str(event.get('confirmed') is not False).lower()
        data_format = event.get('data_format') or 'hex'
        fcnt = event.get('fcnt')

        if app_info is None:
            logger.info('Loading API URL and credentials stored in SSM')
            app_info = load_api_credentials()

        host = app_info['host']

        query_str = f'port={port}&confirmed={conf}&data_format={data_format}'
        query_str = query_str if fcnt is None else f'{query_str}&fcnt={fcnt}'

        url = f'{host}/rest/nodes/{deveui}/payloads/dl?{query_str}'

        logger.info(f'HTTP request: POST {url}, payload: {event["data"]}')

        res = requests.post(
            url,
            data=event['data'],
            auth=(app_info['app_uuid'], app_info['password'])
        )

        logger.info(f'HTTP response: {res.text}')
        try:
            res.raise_for_status()
        except requests.exceptions.HTTPError as http_e:
            return {
                'error': res.text
            }

        return res.json()

    except Exception as e:
        e_type, e_value, e_traceback = sys.exc_info()
        stack_trace = traceback.format_exception(e_type, e_value, e_traceback)
        err = {
            'errorType': e_type.__name__,
            'errorMessage': str(e_value),
            'stackTrace': stack_trace
        }
        logger.error(json.dumps(err))
        return {
            'error': err['errorMessage']
        }


def load_api_credentials(ssm_parameter_path='/orbi_aws_iot/awsAppRef'):
    '''Retrieves the API URL and credentials stored in SSM Parameter store.

    :param ssm_parameter_path: Path to app info in SSM Parameter Store
    :type aws_ssm_param: str
    :returns: the API URL and credentials.
    :rtype: tuple
    '''
    try:
        res = ssm.get_parameter(Name=ssm_parameter_path, WithDecryption=True)
        return json.loads(res['Parameter']['Value'])
    except ssm.exceptions.ParameterNotFound as ssm_e:
        raise Exception('Encountered an error loading the API credentials from SSM.')


class MissingRequiredParamsException(Exception):

    ''' Raised if there are missing required parameters in an event message '''

    def __init__(self):
        self.required_keys = ', '.join(required_keys)

    def __str__(self):
        return f'Invalid event message. Required params: {self.required_keys}'
