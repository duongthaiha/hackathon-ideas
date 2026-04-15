targetScope = 'subscription'

@minLength(1)
@maxLength(64)
@description('Name of the environment that is used to generate a short unique hash for resources.')
param environmentName string

@minLength(1)
@description('Primary location for all resources.')
param location string

@description('Tags to apply to all resources.')
param tags object = {}

var abbrs = loadJsonContent('./abbreviations.json')
var resourceToken = toLower(uniqueString(subscription().id, environmentName, location))
var cosmosDbDatabaseName = 'impact-assessment'

resource rg 'Microsoft.Resources/resourceGroups@2022-09-01' = {
  name: '${abbrs.resourcesResourceGroups}${environmentName}'
  location: location
  tags: union(tags, { 'azd-env-name': environmentName })
}

module containerRegistry './modules/container-registry.bicep' = {
  name: 'container-registry'
  scope: rg
  params: {
    name: '${abbrs.containerRegistryRegistries}${resourceToken}'
    location: location
    tags: tags
  }
}

module cosmosDb './modules/cosmos-db.bicep' = {
  name: 'cosmos-db'
  scope: rg
  params: {
    name: '${abbrs.documentDBDatabaseAccounts}${resourceToken}'
    location: location
    tags: tags
    databaseName: cosmosDbDatabaseName
  }
}

module openAi './modules/openai.bicep' = {
  name: 'openai'
  scope: rg
  params: {
    name: 'oai-${resourceToken}'
    location: location
    tags: tags
  }
}

module containerApps './modules/container-apps.bicep' = {
  name: 'container-apps'
  scope: rg
  params: {
    name: environmentName
    location: location
    tags: tags
    containerRegistryName: containerRegistry.outputs.name
    backendImageName: ''
    frontendImageName: ''
    cosmosAccountEndpoint: cosmosDb.outputs.accountEndpoint
    cosmosDatabaseName: cosmosDb.outputs.databaseName
    azureOpenAiEndpoint: openAi.outputs.endpoint
    azureOpenAiDeployment: openAi.outputs.deploymentName
    azureOpenAiResourceId: openAi.outputs.resourceId
  }
}

output AZURE_CONTAINER_REGISTRY_ENDPOINT string = containerRegistry.outputs.loginServer
output AZURE_CONTAINER_REGISTRY_NAME string = containerRegistry.outputs.name
output AZURE_COSMOS_ENDPOINT string = cosmosDb.outputs.accountEndpoint
output AZURE_COSMOS_DATABASE_NAME string = cosmosDb.outputs.databaseName
output AZURE_RESOURCE_GROUP string = rg.name
output AZURE_OPENAI_ENDPOINT string = openAi.outputs.endpoint
output AZURE_OPENAI_DEPLOYMENT string = openAi.outputs.deploymentName
output BACKEND_URL string = containerApps.outputs.backendUrl
output FRONTEND_URL string = containerApps.outputs.frontendUrl
