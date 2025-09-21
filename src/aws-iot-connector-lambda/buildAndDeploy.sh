pip3 install -t . cfnresponse
pip3 install -t . crhelper
pip3 install -t . requests
chmod -R 755 .
zip -r ../lambda-aws-connector-setup.zip .
aws s3 cp ../lambda-aws-connector-setup.zip s3://orbiwan-aws-integration-eu-west-1/lambda-functions/packages/latest/lambda-aws-connector.zip
