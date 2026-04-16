@description('Name of the Cosmos DB account.')
param name string

@description('Location for the resource.')
param location string

@description('Tags to apply to the resource.')
param tags object = {}

@description('Name of the SQL database to create.')
param databaseName string

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2023-04-15' = {
  name: name
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    locations: [
      {
        locationName: location
        failoverPriority: 0
      }
    ]
    capabilities: [
      {
        name: 'EnableServerless'
      }
    ]
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
  }
}

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2023-04-15' = {
  parent: cosmosAccount
  name: databaseName
  properties: {
    resource: {
      id: databaseName
    }
  }
}

resource assessmentsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: database
  name: 'assessments'
  properties: {
    resource: {
      id: 'assessments'
      partitionKey: {
        paths: [
          '/category'
        ]
        kind: 'Hash'
      }
    }
  }
}

resource historicalDataContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: database
  name: 'historical-data'
  properties: {
    resource: {
      id: 'historical-data'
      partitionKey: {
        paths: [
          '/category'
        ]
        kind: 'Hash'
      }
    }
  }
}

@description('Container for storing multi-turn chat conversations per assessment.')
resource conversationsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: database
  name: 'conversations'
  properties: {
    resource: {
      id: 'conversations'
      partitionKey: {
        paths: [
          '/assessment_id'
        ]
        kind: 'Hash'
      }
    }
  }
}

@description('The endpoint of the Cosmos DB account.')
output accountEndpoint string = cosmosAccount.properties.documentEndpoint

@description('The name of the Cosmos DB account.')
output accountName string = cosmosAccount.name

@description('The name of the database.')
output databaseName string = database.name
