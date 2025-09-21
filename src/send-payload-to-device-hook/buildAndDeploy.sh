pip3 install -t . requests
chmod -R 755 .
zip -r ../lambda-send-downlink.zip .
aws s3 cp ../lambda-send-downlink.zip s3://orbiwan-aws-integration-eu-west-1/lambda-functions/packages/latest/lambda-send-downlink.zip
