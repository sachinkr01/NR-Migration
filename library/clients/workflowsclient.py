import json
import os
import library.utils as utils
import library.migrationlogger as nrlogger
import library.clients.gql as nerdgraph

logger = nrlogger.get_logger(os.path.basename(__file__))

ISSUES_FILTER_DEFAULT_NAME = 'Default Issue Filter name'

class WorkflowsClient:
    def __init__(self):
        pass

    @staticmethod
    def query(func, user_api_key, account_id, region, cursor):
        payload = func(account_id, cursor)
        logger.debug(json.dumps(payload))
        return nerdgraph.GraphQl.post(user_api_key, payload, region)

    @staticmethod
    def workflows(account_id, cursor):
        query = '''query($accountId: Int!, $cursor: String) {
                    actor {
                        account(id: $accountId) {
                            aiWorkflows {
                                workflows (cursor: $cursor) {
                                    entities {
                                        accountId
                                        createdAt
                                        destinationConfigurations {
                                            channelId
                                            name
                                            notificationTriggers
                                            type
                                        }
                                        destinationsEnabled
                                        enrichments {
                                            accountId
                                            configurations {
                                                ... on AiWorkflowsNrqlConfiguration {
                                                    query
                                                }
                                            }
                                            createdAt
                                            id
                                            name
                                            type
                                            updatedAt
                                        }
                                        enrichmentsEnabled
                                        id
                                        issuesFilter {
                                            accountId
                                            id
                                            name
                                            predicates {
                                                attribute
                                                operator
                                                values
                                            }
                                            type
                                        }
                                        lastRun
                                        mutingRulesHandling
                                        name
                                        updatedAt
                                        workflowEnabled
                                    }
                                    nextCursor
                                    totalCount
                                }
                            }
                        }
                    }
                }'''
        variables = {'accountId': account_id, 'cursor': cursor}
        return {'query': query, 'variables': variables}

    @staticmethod
    def create_workflow(workflow, user_api_key, account_id, region):
        logger.info(f"Workflow {workflow['name']} creation started.")
        workflowData = {}
        workflowKeysToCopy = set([
            'destinationsEnabled',
            'enrichmentsEnabled',
            'mutingRulesHandling',
            'name',
            'workflowEnabled'
        ])
        for key, value in workflow.items():
            if key in workflowKeysToCopy:
                workflowData[key] = value
        if len(workflow.get('enrichments', [])) < 1:
            workflowData['enrichments'] = None
        if 'destinationConfigurations' in workflow:
            workflowData['destinationConfigurations'] = [
                {
                    'channelId': dc['targetChannelId'] if 'targetChannelId' in dc else dc['channelId'],
                    'notificationTriggers': dc['notificationTriggers']
                }
                for dc in workflow['destinationConfigurations']
            ]
        predicates = []
        for predicate in workflow['issuesFilter']['predicates']:
            if predicate['attribute'] == 'labels.policyIds':
                target_predicate = {
                    'attribute': predicate['attribute'],
                    'operator': predicate['operator'],
                    'values': predicate['targetValues'] if 'targetValues' in predicate else predicate['values']
                }
                predicates.append(target_predicate)
            else:
                logger.debug(f"Copying existing predicate {predicate}")
                predicates.append(predicate)
        if 'issuesFilter' in workflow:
            if 'name' not in workflow['issuesFilter'] or workflow['issuesFilter']['name'] == '':
                workflow['issuesFilter']['name'] = ISSUES_FILTER_DEFAULT_NAME
            workflowData['issuesFilter'] = {
                'name': workflow['issuesFilter']['name'],
                'predicates': predicates,
                'type': workflow['issuesFilter']['type']
            }
        payload = WorkflowsClient.workflow_payload(account_id, workflowData)
        logger.debug(json.dumps(payload))
        result = nerdgraph.GraphQl.post(user_api_key, payload, region)
        if 'response' in result and len(result['response']['data']['aiWorkflowsCreateWorkflow']['errors']) == 0:
            workflow_id = result['response']['data']['aiWorkflowsCreateWorkflow']['workflow']['id']
            workflow['id'] = workflow_id
            workflow['targetWorkflowId'] = workflow_id
            logger.info(f"Workflow {workflow['name']} with id {workflow_id} creation complete.")
        else:
            logger.error(f"Error: {result.get('response', {}).get('data', {}).get('aiWorkflowsCreateWorkflow', {}).get('errors', 'Unknown error')}")
        return result

    @staticmethod
    def workflow_payload(account_id, workflowData):
        mutation = '''mutation ($accountId: Int!, $workflowData: AiWorkflowsCreateWorkflowInput!) {
            aiWorkflowsCreateWorkflow(
                accountId: $accountId
                createWorkflowData: $workflowData) {
                workflow {
                    id
                    name
                    destinationConfigurations {
                        channelId
                        name
                        type
                        notificationTriggers
                    }
                    enrichmentsEnabled
                    destinationsEnabled
                    issuesFilter {
                        accountId
                        id
                        name
                        predicates {
                            attribute
                            operator
                            values
                        }
                        type
                    }
                    lastRun
                    workflowEnabled
                    mutingRulesHandling
                }
                errors {
                    description
                    type
                }
            }
        }'''
        return {
            'query': mutation,
            'variables': {
                'accountId': int(account_id),
                'workflowData': workflowData
            }
        }

    @staticmethod
    def delete_all_workflows(workflows_by_id, user_api_key, account_id, region, delete_channels=True):
        logger.info(f"Workflow deletion for account {account_id} started.")
        for workflow in workflows_by_id.values():
            WorkflowsClient.delete_workflow(workflow, user_api_key, account_id, region, delete_channels)
        logger.info(f"Workflow deletion for account {account_id} complete.")

    @staticmethod
    def delete_workflow(workflow, user_api_key, account_id, region, delete_channels=True):
        logger.info(f"Workflow {workflow['name']} with id {workflow['id']} deletion started.")
        payload = WorkflowsClient.delete_workflow_payload(account_id, delete_channels, workflow['id'])
        logger.debug(json.dumps(payload))
        result = nerdgraph.GraphQl.post(user_api_key, payload, region)
        if 'response' in result:
            if result['response']['data']['aiWorkflowsDeleteWorkflow']['errors'] is not None:
                logger.error(f"Error: {result['response']['data']['aiWorkflowsDeleteWorkflow']['errors']}")
            else:
                logger.info(f"Workflow {workflow['name']} with id {workflow['id']} deletion complete.")
        return result

    @staticmethod
    def delete_workflow_payload(account_id, delete_channels, id):
        mutation = '''mutation ($accountId: Int!, $deleteChannels: Boolean!, $id: ID!) {
            aiWorkflowsDeleteWorkflow(accountId: $accountId, deleteChannels: $deleteChannels, id: $id) {
                id
                errors {
                    description
                    type
                }
            }
        }'''
        return {
            'query': mutation,
            'variables': {
                'accountId': int(account_id),
                'deleteChannels': delete_channels,
                'id': id
            }
        }