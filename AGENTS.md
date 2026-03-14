# XPoster Architecture & Agent Roles

XPoster is designed with a modular architecture, utilizing distinct agents to handle specific tasks. The system is coordinated by a central Web UI built with Gradio.

## System Components

### 1. The Web UI (Gradio) - `app.py`
The control center of the bot. It mimics a standard Twitter layout, providing visual interfaces for:
*   **The Feed**: Displaying scraped tweets and triggering manual scrapes.
*   **Drafts Queue**: Reviewing, editing, and approving generated text replies and image captions.
*   **Bot Controls**: Selecting LLM models, choosing personas, and configuring auto-approve toggles.
*   **Analytics**: Monitoring the Twitter API usage limits.
*   **Account Management**: Managing dummy accounts for `twscrape`.

It acts as the central state manager, bridging the inputs (Scraper, Image Watcher) to the processing agents (Text/Vision LLMs), and finally to the output (Poster).

### 2. The Scraper Agent - `src/agents/scraper.py`
**Input**: Search queries and dummy account credentials.
**Output**: Raw tweet data (text, author, ID).
**Role**: Utilizes the `twscrape` library to bypass official API reading restrictions. It performs searches based on configured keywords or hashtags to populate the Feed and provide context for the Text Agent.

### 3. The Local Text LLM Agent - `src/agents/text_agent.py`
**Input**: Scraped tweet text, Bot Persona configuration, Conversation Memory.
**Output**: Drafted reply text.
**Role**: Communicates with the local inference server (Ollama or LM Studio). It takes the context of a scraped tweet and the active persona to generate an opinionated, in-character reply. It also maintains a simple memory to recognize regulars or specific interactions.

### 4. The Local Vision LLM Agent - `src/agents/vision_agent.py`
**Input**: Base64-encoded image files, Bot Persona configuration.
**Output**: Drafted image caption.
**Role**: Triggered by the Directory Watcher. It sends the detected image to a local Vision model (e.g., LLaVA) along with a prompt instructing the model to analyze the image and generate a caption fitting the current persona.

### 5. The Directory Watcher - `src/utils/watcher.py`
**Input**: File system events in the `images/` directory.
**Output**: Triggers the Vision Agent.
**Role**: A background service (using `watchdog`) that continuously monitors the designated local image folder. When a new file is added, it reads the file and initiates the vision processing pipeline.

### 6. The Posting Agent - `src/agents/poster.py`
**Input**: Approved text drafts or approved image drafts (with captions).
**Output**: Published Twitter posts, Updated API usage statistics.
**Role**: Utilizes `tweepy` to interact with the official Twitter API. It handles publishing text replies and uploading media via the v1.1 endpoint before creating the final post with the v2 endpoint. It meticulously tracks outgoing requests to ensure the bot stays within the 1,500 monthly limit, saving state locally.

### 7. LLM Client Utility - `src/utils/llm_client.py`
**Role**: A helper module that actively scans `localhost:11434` (Ollama) and `localhost:1234` (LM Studio) to discover available models. It provides this list to the Web UI for the user to select from dynamically.
