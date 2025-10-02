# Follow steps below to run application

***

* Use cloudFormation template cfn\Netmore-CFT-Sample.yaml to deploy the resources. By deploying you achieve the following:
  
  1. Create an AWS IoT policy to allow data transmission from Netmore.
  2. Provision an X.509 certificate.
  3. Attach the policy to the X.509 certificate.
  4. Provide the X.509 certificate and AWS IoT endpoint to set up the bi-directional connector using secure HTTPS.
  5. Subscribe registered devices in platform to the bi-directional connector.
  6. Add all required AWS IoT rules and AWS Lambda functions to ensure real-time synchronization between Netmore and AWS IoT Core.
* NOTE - The lambda code is stored in S3 bucket and downloaded during resource creation