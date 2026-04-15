@description('Name of the Azure Container Registry.')
param name string

@description('Location for the resource.')
param location string

@description('Tags to apply to the resource.')
param tags object = {}

resource containerRegistry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: true
  }
}

@description('The login server URL of the container registry.')
output loginServer string = containerRegistry.properties.loginServer

@description('The name of the container registry.')
output name string = containerRegistry.name
