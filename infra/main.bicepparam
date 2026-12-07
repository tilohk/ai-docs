using './main.bicep'

param imageTag = readEnvironmentVariable('IMAGE_TAG')
param githubRepo = 'tilohk@154892356/ai-docs@1486276099'
param developerPrincipalId = '7985e373-d0a4-4da0-9887-cc288f5ae26e'