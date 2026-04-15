@description('Name of the Azure OpenAI account.')
param name string

@description('Location for the resource.')
param location string

@description('Tags to apply to all resources.')
param tags object = {}

@description('Name of the model deployment.')
param deploymentName string = 'gpt-4o-mini'

@description('Model name to deploy.')
param modelName string = 'gpt-4o-mini'

@description('Model version.')
param modelVersion string = '2024-07-18'

@description('SKU capacity (tokens per minute in thousands).')
param skuCapacity int = 30

resource openAiAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: name
  location: location
  tags: tags
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: name
    publicNetworkAccess: 'Enabled'
    disableLocalAuth: false
  }
}

resource modelDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: openAiAccount
  name: deploymentName
  sku: {
    name: 'GlobalStandard'
    capacity: skuCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: modelName
      version: modelVersion
    }
  }
}

@description('The endpoint of the Azure OpenAI account.')
output endpoint string = openAiAccount.properties.endpoint

@description('The name of the Azure OpenAI account.')
output accountName string = openAiAccount.name

@description('The name of the model deployment.')
output deploymentName string = modelDeployment.name

@description('The primary key of the Azure OpenAI account.')
output apiKey string = openAiAccount.listKeys().key1
