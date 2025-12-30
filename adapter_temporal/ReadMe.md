# Setup

### One-time
Install the Temporal Python SDK. in this repo, the Temporal SDK is installed automatically when you install the dependencies in `requirements.txt`.

```python -m pip install temporalio```

Install the Temporal CLI (e.g., using Homebrew on macOS):

```brew install temporal```

### Running

1. In terminal, start a local development Temporal Server.

```temporal server start-dev```

`localhost:7233` is the default address and port for the Temporal Frontend Service when running a local Temporal development server. This is where your Temporal Clients and Workers connect to interact with the Temporal Platform.

When you start the local Temporal Service using the Temporal CLI (e.g., with a command like temporal server start-dev), it automatically starts the Frontend Service on `localhost:7233` and the Temporal Web UI on `http://localhost:8233`.

This setup provides a convenient way to develop and test Temporal applications locally without needing to configure a full production-ready Temporal Cluster. Most Temporal SDKs will default to connecting to `localhost:7233` if no other connection address is specified.

2. In browser, access the Temporal Web UI, usually accessible at `http://localhost:8233/namespaces/default/workflows`.

![](../documentation/temporal-server-workflows-dashboard.jpg)

3. In another terminal, start the fake-news API, (see `/adapter/ReadMe.md`). You can view the feed in your browser at `http://127.0.0.1:8000`

4. In another terminal, run the project venv and start the Temporal Worker

```python run_worker.py ```

5. In another terminal, run the project venv and start the Temporal Workflow

``` python adapter_temporal/run_workflow.py ```

### Orchestration

Use Workflows to orchestrate the execution of your data pipeline's steps. The Workflow will be responsible for executing the Activities, or steps, in your data pipeline, and handle any failures that may occur using retries and timeouts.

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
                ┌─────────────┴─────────────┐
                ▼                           ▼
    ┌───────────────────────┐    ┌───────────────────────┐
    │ identify_extract_item │    │ add_update_inventory  │
    │ Identify type & ID    │    │ Add to inventory DB   │
    └───────────────────────┘    └───────────────────────┘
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
                    │ Return transformed  │
                    │ payloads            │
                    └─────────────────────┘
```

### Workflow Components

**TemporalAdapterWorkflow** (Main Workflow)
- Extracts content from the fake-news CMS API
- Identifies each content item's type and generates Arc XP IDs
- Creates inventory records for tracking
- Spawns child workflows for content transformation

**AdapterTransformWorkflow** (Child Workflow)
- Receives identified content items with metadata (org, env, website)
- Transforms content using the appropriate converter (StoryConverter, ImageConverter, etc.)
- Returns transformed payloads including migration center payload and image sources

### Activities

- **call_extract_api**: Fetches content from the fake-news CMS source
- **identify_extract_item**: Identifies content type and generates Arc XP identifiers
- **add_update_inventory**: Manages inventory tracking in SQLite database
- **transform_content_item**: Converts source content to Arc XP ANS format using appropriate converter
