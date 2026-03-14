import gradio as gr
import threading
import time
import os
import sys
from dotenv import load_dotenv

# Add the project root to the python path so imports work correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agents import scraper, text_agent, vision_agent, poster
from src.utils import llm_client, watcher

load_dotenv()

# --- Global State ---
drafts_text = []
drafts_image = []

# --- Helper Functions ---
def refresh_models():
    models = llm_client.get_available_models()
    return gr.Dropdown(choices=models, value=models[0] if models else None), gr.Dropdown(choices=models, value=models[0] if models else None)

def refresh_personas():
    personas = text_agent.get_available_personas()
    return gr.Dropdown(choices=personas, value=personas[0] if personas else None)

def scrape_and_generate(query, text_model, persona, auto_approve):
    if not text_model:
        return "Please select a text model first.", get_text_drafts_ui()

    text_agent.load_persona(persona)

    status = f"Scraping tweets for {query}...\n"
    yield status, get_text_drafts_ui()

    try:
        tweets = scraper.scrape_search_sync(query, limit=5)
        if not tweets:
            status += "No tweets found or scraper not configured correctly (check accounts).\n"
            yield status, get_text_drafts_ui()
            return

        for tweet in tweets:
            status += f"Generating reply for tweet by @{tweet['author']}...\n"
            yield status, get_text_drafts_ui()

            reply = text_agent.generate_reply(text_model, tweet)

            if auto_approve:
                success, msg = poster.post_text(reply, reply_to_tweet_id=tweet["id"])
                status += f"Auto-approved! {msg}\n"
            else:
                drafts_text.append({
                    "tweet_id": tweet["id"],
                    "original_text": tweet["text"],
                    "author": tweet["author"],
                    "reply": reply
                })
                status += "Added to drafts.\n"
            yield status, get_text_drafts_ui()

    except Exception as e:
        status += f"Error during scraping/generation: {str(e)}\n"
        yield status, get_text_drafts_ui()

def get_text_drafts_ui():
    if not drafts_text:
        return "No text drafts waiting."

    display = ""
    for i, draft in enumerate(drafts_text):
        display += f"### Draft {i}\n**Replying to @{draft['author']}**: {draft['original_text']}\n**Generated Reply**: {draft['reply']}\n\n"
    return display

def get_image_drafts_ui():
    if not drafts_image:
        return "No image drafts waiting."

    display = ""
    for i, draft in enumerate(drafts_image):
        display += f"### Draft {i}\n**Image**: {draft['image_path']}\n**Generated Caption**: {draft['caption']}\n\n"
    return display

def approve_text_draft(draft_index_str, edited_text):
    try:
        index = int(draft_index_str)
        if 0 <= index < len(drafts_text):
            draft = drafts_text.pop(index)
            # Use the edited text if provided, otherwise the original draft text
            final_text = edited_text if edited_text.strip() else draft['reply']
            success, msg = poster.post_text(final_text, reply_to_tweet_id=draft['tweet_id'])
            return f"Approved & Posted! {msg}", get_text_drafts_ui(), get_usage_text()
        return "Invalid draft index.", get_text_drafts_ui(), get_usage_text()
    except Exception as e:
        return f"Error: {str(e)}", get_text_drafts_ui(), get_usage_text()

def approve_image_draft(draft_index_str, edited_caption):
    try:
        index = int(draft_index_str)
        if 0 <= index < len(drafts_image):
            draft = drafts_image.pop(index)
            final_caption = edited_caption if edited_caption.strip() else draft['caption']
            success, msg = poster.post_image(draft['image_path'], final_caption)
            return f"Approved & Posted! {msg}", get_image_drafts_ui(), get_usage_text()
        return "Invalid draft index.", get_image_drafts_ui(), get_usage_text()
    except Exception as e:
        return f"Error: {str(e)}", get_image_drafts_ui(), get_usage_text()

def get_usage_text():
    poster._load_usage()
    count = poster.usage.get("monthly_count", 0)
    return f"**{count} / 1500** posts used this month."

def add_twscrape_account(username, password, email, email_password):
    try:
        res = scraper.add_account_sync(username, password, email, email_password)
        return res
    except Exception as e:
        return str(e)

# --- Background Worker for Images ---
def image_worker():
    watcher.start()
    while True:
        image_path = watcher.get_new_image()
        if image_path:
            # We need to access gradio state from this thread safely.
            # For simplicity in this local tool, we rely on the global drafts list
            # The user will need to refresh the UI or we use gr.Timer in the UI to poll.

            # Note: We don't have direct access to UI values here easily.
            # In a full app, we'd store selected models in a shared config.
            # We will handle this in Gradio's state instead by polling the queue from the UI.
            pass
        time.sleep(1)

# Start watcher but we'll poll it from Gradio
watcher.start()

def poll_image_queue(vision_model, persona, auto_approve):
    image_path = watcher.get_new_image()
    if image_path:
        # Give file system a moment to fully write the file
        # since we removed the blocking time.sleep from the watcher thread
        time.sleep(1)

        if not vision_model:
            print(f"Detected {image_path} but no vision model selected.")
            return get_image_drafts_ui()

        vision_agent.load_persona(persona)
        caption = vision_agent.generate_caption(vision_model, image_path)

        if auto_approve:
            poster.post_image(image_path, caption)
        else:
            drafts_image.append({
                "image_path": image_path,
                "caption": caption
            })
    return get_image_drafts_ui()

# --- Gradio UI ---
with gr.Blocks(title="XPoster Control Center") as app:
    gr.Markdown("# 🐦 XPoster - Local AI Twitter Bot")

    with gr.Row():
        # Left Sidebar: Controls & Analytics
        with gr.Column(scale=1):
            gr.Markdown("### 🎛️ Bot Controls")

            with gr.Group():
                gr.Markdown("**Local Models**")
                btn_refresh_models = gr.Button("🔄 Scan for Local Models")
                dropdown_text_model = gr.Dropdown(label="Text Model (Ollama/LMStudio)", interactive=True)
                dropdown_vision_model = gr.Dropdown(label="Vision Model (Ollama/LMStudio)", interactive=True)

            with gr.Group():
                gr.Markdown("**Personality**")
                btn_refresh_personas = gr.Button("🔄 Refresh Personas")
                dropdown_persona = gr.Dropdown(label="Active Persona", interactive=True)

            with gr.Group():
                gr.Markdown("**Autonomy Settings**")
                toggle_auto_text = gr.Checkbox(label="Auto-Approve Text Replies", value=False)
                toggle_auto_image = gr.Checkbox(label="Auto-Approve Image Posts", value=False)

            with gr.Group():
                gr.Markdown("### 📊 API Analytics")
                usage_display = gr.Markdown(get_usage_text())
                btn_refresh_usage = gr.Button("Refresh Usage")

        # Center: Feed & Drafts
        with gr.Column(scale=2):
            with gr.Tabs():
                with gr.Tab("📱 The Feed (Scraper)"):
                    gr.Markdown("Search Twitter to find content for the bot to reply to.")
                    with gr.Row():
                        input_query = gr.Textbox(label="Search Query", value=os.getenv("DEFAULT_SEARCH_QUERY", "#Anime"))
                        btn_scrape = gr.Button("Scrape & Generate Replies", variant="primary")

                    status_output = gr.Textbox(label="Status Console", lines=5, interactive=False)

                with gr.Tab("📝 Text Drafts"):
                    gr.Markdown("Review generated replies before they are posted.")
                    text_drafts_display = gr.Markdown(get_text_drafts_ui())

                    with gr.Row():
                        draft_idx_text = gr.Textbox(label="Draft Index to Approve", placeholder="e.g., 0")
                        edited_text_draft = gr.Textbox(label="Edit Reply (Optional)", lines=2)
                    btn_approve_text = gr.Button("✅ Approve & Post Text", variant="primary")
                    status_text_approve = gr.Textbox(label="Post Status", interactive=False)

                with gr.Tab("🖼️ Image Drafts"):
                    gr.Markdown("Drop images in `images/` folder. They will appear here.")

                    # Invisible timer to poll the watcher queue
                    timer = gr.Timer(3)

                    image_drafts_display = gr.Markdown(get_image_drafts_ui())

                    with gr.Row():
                        draft_idx_img = gr.Textbox(label="Draft Index to Approve", placeholder="e.g., 0")
                        edited_img_caption = gr.Textbox(label="Edit Caption", lines=2)
                    btn_approve_img = gr.Button("✅ Approve & Post Image", variant="primary")
                    status_img_approve = gr.Textbox(label="Post Status", interactive=False)

                with gr.Tab("⚙️ Settings (Accounts)"):
                    gr.Markdown("Manage `twscrape` dummy accounts here.")
                    with gr.Row():
                        acc_user = gr.Textbox(label="Username")
                        acc_pass = gr.Textbox(label="Password", type="password")
                        acc_email = gr.Textbox(label="Email")
                        acc_epass = gr.Textbox(label="Email Password", type="password")
                    btn_add_acc = gr.Button("Add & Login Account")
                    acc_status = gr.Textbox(label="Account Status", interactive=False)

    # --- Event Wiring ---

    # Initialize Models & Personas on load
    app.load(refresh_models, outputs=[dropdown_text_model, dropdown_vision_model])
    app.load(refresh_personas, outputs=[dropdown_persona])

    btn_refresh_models.click(refresh_models, outputs=[dropdown_text_model, dropdown_vision_model])
    btn_refresh_personas.click(refresh_personas, outputs=[dropdown_persona])
    btn_refresh_usage.click(get_usage_text, outputs=[usage_display])

    btn_scrape.click(
        scrape_and_generate,
        inputs=[input_query, dropdown_text_model, dropdown_persona, toggle_auto_text],
        outputs=[status_output, text_drafts_display]
    )

    btn_approve_text.click(
        approve_text_draft,
        inputs=[draft_idx_text, edited_text_draft],
        outputs=[status_text_approve, text_drafts_display, usage_display]
    )

    btn_approve_img.click(
        approve_image_draft,
        inputs=[draft_idx_img, edited_img_caption],
        outputs=[status_img_approve, image_drafts_display, usage_display]
    )

    btn_add_acc.click(
        add_twscrape_account,
        inputs=[acc_user, acc_pass, acc_email, acc_epass],
        outputs=[acc_status]
    )

    # Polling the watcher
    timer.tick(
        poll_image_queue,
        inputs=[dropdown_vision_model, dropdown_persona, toggle_auto_image],
        outputs=[image_drafts_display]
    )

if __name__ == "__main__":
    print("Starting XPoster Web UI...")
    app.launch(server_name="127.0.0.1", server_port=7860, theme=gr.themes.Soft())
