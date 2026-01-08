import boto3

# Conexão com DynamoDB
dynamodb = boto3.resource(
    'dynamodb',
    aws_access_key_id='AKIA',
    aws_secret_access_key='...',
    region_name='us-east-1'
)

log_table = dynamodb.Table('Logs')  # Nome da tabela

# Buscar todos os logs
response = log_table.scan()

# Imprimir logs
for item in response['Items']:
    print(item)
