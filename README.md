# XPoster: Local AI Twitter Bot

XPoster is an automated, completely locally-run Twitter (X) bot managed by a custom Web UI. It uses local Large Language Models (LLMs) for both text replies and autonomous image posting. It leverages `twscrape` to read tweets, local LLMs (via Ollama or LM Studio) to generate context-aware replies and image captions, and `tweepy` to publish posts.

## Features

*   **Twitter-Clone Web UI**: Built with Gradio, featuring a Feed, Drafts Queue, and Analytics.
*   **Local LLM Integration**: Automatically detects running Ollama and LM Studio instances. Select your preferred Text and Vision models directly from the UI.
*   **Autonomous Image Posting**: A background service watches the `images/` folder. When an image is dropped in, it is automatically processed by a local Vision model and placed in the drafts queue (or auto-posted if enabled).
*   **Context-Aware Text Replies**: Scrapes tweets based on your search criteria, generating replies matching a selected "Persona".
*   **Drafts & Auto-Approval**: Review and edit generated replies and captions before posting, or enable auto-approval for fully autonomous operation.
*   **Persona Management**: Load different bot personalities from JSON files to customize its tone and interests.
*   **API Usage Tracking**: Built-in tracker to ensure you stay within the Twitter v2 Free Tier limits (1,500 monthly posts).

## Architecture

Please see [`AGENTS.md`](AGENTS.md) for a detailed breakdown of the bot's architecture and the distinct agent roles.

## Local Setup Instructions

### 1. Prerequisites

*   Python 3.10+
*   A local LLM Inference Server (Choose one or both):
    *   **Ollama**: [Download and Install](https://ollama.com/). Runs by default on `localhost:11434`.
    *   **LM Studio**: [Download and Install](https://lmstudio.ai/). Start the local inference server (runs by default on `localhost:1234`).
*   Twitter Developer Account: You need a project with v2 Free Tier access to get your API keys.
*   Dummy Twitter Account(s): Required for `twscrape` to perform searches.

### 2. Installation

1.  **Clone the repository and navigate to the directory.**
2.  **Create a virtual environment (recommended):**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    ```
3.  **Install the dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

### 3. Configuration

1.  **Environment Variables**:
    *   Copy `.env.example` to `.env`:
        ```bash
        cp .env.example .env
        ```
    *   Fill in your Twitter API keys in the `.env` file. These are used for *posting* via Tweepy.
2.  **Image Directory**:
    *   Ensure the `images/` directory exists in the root of the project (it should have been created). Drop images here for the bot to process.
3.  **Personas**:
    *   Add your persona JSON files to the `config/` directory. An example `anime_fan.json` is provided.

### 4. Setting up `twscrape`

`twscrape` requires dummy accounts to bypass official API reading restrictions. You can manage these directly from the "Settings" tab in the Gradio Web UI, or via the command line:

```bash
twscrape add_accounts accounts.txt format:username:password:email:email_password
twscrape login_accounts
```
*(See `twscrape` documentation for more details if using the CLI).*

### 5. Running the Application

1.  **Start your Local LLM Server**: Ensure Ollama or LM Studio is running. Pull the models you wish to use (e.g., `ollama run llama3`, `ollama run llava`).
2.  **Launch the Web UI**:
    ```bash
    python src/app.py
    ```
3.  **Open your browser**: Navigate to the local URL provided in the terminal (usually `http://127.0.0.1:7860`).

## Usage Guide

1.  **Settings Tab**: Connect your `twscrape` accounts here first.
2.  **Controls Sidebar**:
    *   Select your Text and Vision models from the dropdowns (these auto-populate based on running servers).
    *   Choose a Persona.
    *   Toggle Auto-Approve settings as desired.
3.  **Feed Tab**: Enter a search query (e.g., `#Anime`) and click "Scrape New Tweets". The bot will fetch tweets and generate draft replies.
4.  **Drafts Tab**: Review, edit, and manually "Approve & Post" text replies and image posts.
5.  **Image Posting**: Simply drop an image file (PNG, JPG) into the local `images/` directory. The watcher will process it, and it will appear in the Image Drafts queue shortly after.
