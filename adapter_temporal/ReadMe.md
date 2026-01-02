# Setup

### One-time
Install the Temporal Python SDK. in this repo, the Temporal SDK is installed automatically when you install the dependencies in `requirements.txt`.

```python -m pip install temporalio```

Install the Temporal CLI (e.g., using Homebrew on macOS):

```brew install temporal```

### Running

1. In a terminal, run the project venv and start a local development Temporal Server.

```temporal server start-dev```

`localhost:7233` is the default address and port for the Temporal Frontend Service when running a local Temporal development server. This is where your Temporal Clients and Workers connect to interact with the Temporal Platform.

When you start the local Temporal Service using the Temporal CLI (e.g., with a command like temporal server start-dev), it automatically starts the Frontend Service on `localhost:7233` and the Temporal Web UI on `http://localhost:8233`.

This setup provides a convenient way to develop and test Temporal applications locally without needing to configure a full production-ready Temporal Cluster. Most Temporal SDKs will default to connecting to `localhost:7233` if no other connection address is specified.

2. Populate an `.env` file at the root of the `example-etl-adapter` repository with appropriate values for
- an Arc XP bearer Token (`BEARER_TOKEN`)
- the Arc XP environment where your objects are to be saved: sandbox or production (`ENV`)
- the Arc XP organization id (`ORG`)
- the Arc XP website id where the objects are to be saved (`WEBSITE`)
- (Optional) Temporal server URL (`TEMPORAL_SERVER_URL`, defaults to `localhost:7233`)
- (Optional) Extract API endpoint URL (`EXTRACT_API_URL`, defaults to `http://127.0.0.1:8000/`)

4. In another terminal, run the project venv and start the fake-news API, (see `/adapter/ReadMe.md`). You can view the feed in your browser at `http://127.0.0.1:8000`

### Orchestration

Use Workflows to orchestrate the execution of your data pipeline's steps. The Workflow will be responsible for executing the Activities, or steps, in your data pipeline, and handle any failures that may occur using retries and timeouts.

5. In another terminal, run the project venv and start the Temporal Worker

```python run_worker.py ```

**Note:** When you make changes to workflow or activity code, you need to stop `run_worker.py` (Ctrl+C) and run it again to pick up the changes.

6. In another terminal, run the project venv and start the Temporal Workflow.  This will cause temporal to pull in the entire feed from Fast API and process each item to transform the stories, their images, and send the transformed content to Arc XP.

``` python adapter_temporal/run_workflow.py ```

7. In a browser, access the Temporal Web UI, usually accessible at `http://localhost:8233/namespaces/default/workflows`.

![](../documentation/temporal-server-workflows-dashboard.jpg)

You will see logs print to the terminal window where `run_worker.py` is operating, or you can follow the visual path of the processes in the Temporal Web UI.

**Note:** An example log file output is included in the `fixtures` directory. The log file shows the entire output of one pass at processing fake-news content into Arc XP content.

```shell
INFO:temporalio.workflow:Starting AdapterTransformWorkflow for ans_id: TUQRVGSOLVSUFNW4DX24ZRFQKQ ({'attempt': 1, 'namespace': 'default', 'run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_type': 'AdapterTransformWorkflow'})
INFO:temporalio.workflow:Content type: story, Converter: StoryConverter ({'attempt': 1, 'namespace': 'default', 'run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_type': 'AdapterTransformWorkflow'})
INFO:temporalio.workflow:Calling transform_content_item activity ({'attempt': 1, 'namespace': 'default', 'run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_type': 'AdapterTransformWorkflow'})
INFO:temporalio.workflow:Item 2 identified: ans_id=TUQRVGSOLVSUFNW4DX24ZRFQKQ, type=story ({'attempt': 1, 'namespace': 'default', 'run_id': '395292c6-ee46-4b4f-9db5-1015c113fbcd', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'temporal-adapter-workflow', 'workflow_type': 'TemporalAdapterWorkflow'})
INFO:temporalio.workflow:Inventorying item TUQRVGSOLVSUFNW4DX24ZRFQKQ story ({'attempt': 1, 'namespace': 'default', 'run_id': '395292c6-ee46-4b4f-9db5-1015c113fbcd', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'temporal-adapter-workflow', 'workflow_type': 'TemporalAdapterWorkflow'})
INFO:temporalio.activity:Inventory content item: TUQRVGSOLVSUFNW4DX24ZRFQKQ story ({'activity_id': '5', 'activity_type': 'add_update_inventory', 'attempt': 1, 'namespace': 'default', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'temporal-adapter-workflow', 'workflow_run_id': '395292c6-ee46-4b4f-9db5-1015c113fbcd', 'workflow_type': 'TemporalAdapterWorkflow'})
INFO:temporalio.activity:Converting TUQRVGSOLVSUFNW4DX24ZRFQKQ story using StoryConverter ({'activity_id': '1', 'activity_type': 'transform_content_item', 'attempt': 1, 'namespace': 'default', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'workflow_type': 'AdapterTransformWorkflow'})
Database created/opened at: /Users/Repositories/example-etl-adapter/adapter/databases/example_etl_fakenews_inventory_sandbox.db
INFO:temporalio.activity:Successfully converted TUQRVGSOLVSUFNW4DX24ZRFQKQ. Images to convert: 1 ({'activity_id': '1', 'activity_type': 'transform_content_item', 'attempt': 1, 'namespace': 'default', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'workflow_type': 'AdapterTransformWorkflow'})
INFO:temporalio.workflow:Inventorying transformed item TUQRVGSOLVSUFNW4DX24ZRFQKQ ({'attempt': 1, 'namespace': 'default', 'run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_type': 'AdapterTransformWorkflow'})
INFO:temporalio.workflow:Identifying item 3/15 ({'attempt': 1, 'namespace': 'default', 'run_id': '395292c6-ee46-4b4f-9db5-1015c113fbcd', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'temporal-adapter-workflow', 'workflow_type': 'TemporalAdapterWorkflow'})
INFO:temporalio.activity:Inventory content item: TUQRVGSOLVSUFNW4DX24ZRFQKQ story ({'activity_id': '2', 'activity_type': 'add_update_inventory', 'attempt': 1, 'namespace': 'default', 'task_queue': 'temporal-adapter-task-queue', 'workflow_id': 'transform_TUQRVGSOLVSUFNW4DX24ZRFQKQ', 'workflow_run_id': '019b70d0-4532-7130-81a7-e72292f7608b', 'workflow_type': 'AdapterTransformWorkflow'})
Database created/opened at: /Users/Repositories/example-etl-adapter/adapter/databases/example_etl_fakenews_inventory_sandbox.db

```
## Workflow Architecture

The Temporal adapter uses a two-level workflow architecture:

```
┌─────────────────────────────────────────────────────────────────┐
│                    TemporalAdapterWorkflow                       │
│                      (Main Workflow)                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ call_extract_api     │
                    │ Extract from API    │
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │   For each item     │
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ identify_extract_item│
                    │ Identify type & ID  │
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ add_update_inventory │
                    │ Status: "inventoried"│
                    └─────────────────────┘
                              │
                              ▼
    ┌───────────────────────────────────────────────────────┐
    │         Start AdapterTransformWorkflow                 │
    │              (Child Workflow)                          │
    └───────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ transform_content_   │
                    │ item                │
                    │ Convert to ANS      │
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ add_update_inventory │
                    │ Status: "transformed"│
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ If images exist:    │
                    │ transform_image_item│
                    │ (async, parallel)   │
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ load_to_arcxp        │
                    │ Submit to Migration │
                    │ Center API          │
                    └─────────────────────┘
                              │
                              ▼
                    ┌─────────────────────┐
                    │ add_update_inventory │
                    │ Status: "transformed_│
                    │ and_submitted_to_   │
                    │ migration_center"   │
                    └─────────────────────┘
```

### Workflow Components

**TemporalAdapterWorkflow** (Main Workflow)
- Extracts content from the fake-news CMS API
- Identifies each content item's type and generates Arc XP IDs
- Creates inventory records with "inventoried" status
- Spawns child workflows for content transformation

**AdapterTransformWorkflow** (Child Workflow)
- Receives identified content items with metadata (org, env, website)
- Transforms content using the appropriate converter (StoryConverter, ImageConverter, etc.)
- Updates inventory with "transformed" status
- Transforms images asynchronously if present in content
- Loads transformed content to Arc XP using Bulk Migration Center API
- Updates inventory with "transformed_and_submitted_to_migration_center" status
- Handles errors gracefully: logs source content and continues processing

### Activities

- **call_extract_api**: Fetches content from the fake-news CMS source
- **identify_extract_item**: Identifies content type and generates Arc XP identifiers
- **add_update_inventory**: Manages inventory tracking in SQLite database with status notes
- **transform_content_item**: Converts source content to Arc XP ANS format using appropriate converter
- **transform_image_item**: Converts image URLs to Arc XP ANS format
- **load_to_arcxp**: Submits transformed content to Arc XP using Bulk Migration Center API (handles 50-item limit by chunking)
