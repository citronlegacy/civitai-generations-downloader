import time
import json
from pathlib import Path
from typing import Generator, Optional

import gradio as gr

from storage import (load_config, save_config, ensure_data_paths, generation_filepath, 
                     media_filepath, generation_exists, get_saved_generation_ids, 
                     get_oldest_saved_generation_id, is_within_days)
import api as civitai_api


CONFIG = load_config()


def save_api_key(api_key: str):
    cfg = load_config()
    cfg["api_key"] = api_key.strip()
    save_config(cfg)
    return "API key saved."


def save_download_path(path: str):
    cfg = load_config()
    cfg["download_path"] = path.strip() or cfg.get("download_path", "generations")
    save_config(cfg)
    ensure_data_paths(cfg["download_path"])
    return f"Download path saved: {cfg['download_path']}"


def _extract_images_from_generation(generation: dict):
    # Support both legacy `images` and new `steps` structure
    if "images" in generation and isinstance(generation["images"], list):
        return generation["images"]

    images = []
    for step in generation.get("steps", []):
        for img in step.get("images", []):
            images.append(img)
    return images


def start_download(mode: str = "Latest", max_pages: int = 0, max_images: int = 0) -> Generator[str, None, None]:
    """
    Download generations based on the selected mode:
    - Latest: Start from most recent, stop when already-saved data is reached
    - Oldest: Resume from oldest saved generation ID (download backwards)
    - Favorited/Liked/Disliked: Filter by workflow tags, last 30 days
    - All: Download all generations in last 30 days, filling gaps
    """
    cfg = load_config()
    api_key = cfg.get("api_key", "")
    base = cfg.get("download_path", "generations")
    ensure_data_paths(base)

    if not api_key:
        yield "No API key set. Please enter and click 'Save API Key'."
        return

    # Determine tags based on mode
    tags = []
    filter_30_days = False
    stop_on_existing = False
    resume_from_oldest = False
    
    if mode == "Latest":
        yield "Mode: Latest - downloading from most recent until existing data"
        stop_on_existing = True
    elif mode == "Oldest":
        yield "Mode: Oldest - resuming from oldest saved generation"
        resume_from_oldest = True
    elif mode == "Favorited":
        yield "Mode: Favorited - downloading favorited items from last 30 days"
        tags = ["favorited"]
        filter_30_days = True
    elif mode == "Liked":
        yield "Mode: Liked - downloading liked items from last 30 days"
        tags = ["liked"]
        filter_30_days = True
    elif mode == "Disliked":
        yield "Mode: Disliked - downloading disliked items from last 30 days"
        tags = ["disliked"]
        filter_30_days = True
    elif mode == "All":
        yield "Mode: All - downloading all generations from last 30 days"
        filter_30_days = True
    else:
        yield f"Unknown mode: {mode}. Defaulting to Latest."
        stop_on_existing = True

    # For Oldest mode, check if we have saved data to resume from
    if resume_from_oldest:
        oldest_id = get_oldest_saved_generation_id(base)
        if oldest_id:
            yield f"Found oldest saved generation: {oldest_id}. Continuing from there..."
        else:
            yield "No saved generations found. Starting from most recent."

    yield "Starting download..."

    cursor = None
    pages = 0
    total_gens = 0
    total_images = 0
    skipped_gens = 0
    found_oldest = False if resume_from_oldest else None

    while True:
        items, next_cursor, error = civitai_api.get_generations(cursor, tags, api_key)
        if error:
            yield f"Error fetching generations: {error}"
            return

        if not items:
            yield "No more generations available."
            break

        for gen in items:
            gen_id = gen.get("id")
            created_at = gen.get("createdAt", "1970-01-01T00:00:00.000Z")
            
            # For Oldest mode: skip until we find the oldest saved, then start saving
            if resume_from_oldest and not found_oldest:
                if gen_id == oldest_id:
                    found_oldest = True
                    yield f"Reached oldest saved generation {gen_id}. Starting to save new items..."
                skipped_gens += 1
                continue
            
            # Filter by date if needed (30 days)
            if filter_30_days and not is_within_days(created_at, 30):
                yield f"Generation {gen_id} is older than 30 days. Stopping."
                return
            
            # Check if already exists
            if generation_exists(base, gen_id):
                if stop_on_existing:
                    yield f"Found existing generation {gen_id}. Stopping (Latest mode)."
                    return
                elif mode == "All":
                    skipped_gens += 1
                    continue  # Skip but keep going to fill gaps
            
            fp = generation_filepath(base, created_at, gen_id)
            try:
                with open(fp, "w", encoding="utf-8") as f:
                    json.dump(gen, f, indent=2)
            except Exception as e:
                yield f"Error saving generation {gen_id}: {e}"
                continue

            total_gens += 1

            images = _extract_images_from_generation(gen)
            for img in images:
                img_id = img.get("id") or "img"
                seed = img.get("seed") or 0
                url = img.get("url")
                if not url:
                    continue

                date = created_at[:10]
                media_fp = media_filepath(base, date, gen_id, seed, img_id)
                success, msg = civitai_api.download_media(url, media_fp, api_key)
                if not success:
                    yield f"Failed to download media {url}: {msg}"
                else:
                    total_images += 1
                    yield f"Saved media: {media_fp}"
                # stop if we've reached the requested max images
                if max_images and total_images >= max_images:
                    yield f"Reached max images ({max_images}). Stopping."
                    return

        pages += 1
        status = f"Page {pages}: saved {total_gens} gens, {total_images} images"
        if skipped_gens:
            status += f" (skipped {skipped_gens})"
        yield status

        if max_pages and pages >= max_pages:
            yield f"Reached max pages ({max_pages}). Stopping."
            break

        if not next_cursor or next_cursor == cursor:
            yield f"Finished. Saved {total_gens} generations, {total_images} images."
            if skipped_gens:
                yield f"Skipped {skipped_gens} existing generations."
            break

        cursor = next_cursor
        # be polite
        time.sleep(0.1)


def build_ui():
    cfg = load_config()

    with gr.Blocks(title="CivitAIGenerationsDownloader") as demo:
        gr.Markdown("# CivitAIGenerationsDownloader")
        gr.Markdown("Thanks for using Citron's CivitAIGenerationsDownloader! Please check out the official GitHub for updates: https://github.com/citronlegacy")

        with gr.Row():
            api_input = gr.Textbox(label="API Key", value=cfg.get("api_key", ""), type="password")
            save_api_btn = gr.Button("Save API Key")
            api_status = gr.Textbox(label="API status", interactive=False)

        with gr.Row():
            dl_path = gr.Textbox(label="Download location", value=cfg.get("download_path", "generations"))
            save_path_btn = gr.Button("Save download path")
            path_status = gr.Textbox(label="Path status", interactive=False)

        with gr.Row():
            mode = gr.Dropdown(
                label="Download Mode",
                choices=["Latest", "Oldest", "Favorited", "Liked", "Disliked", "All"],
                value="Latest"
            )

        with gr.Row():
            max_pages = gr.Number(label="Max pages (0 = all)", value=0, precision=0)
            max_images = gr.Number(label="Max images (0 = all)", value=0, precision=0)

        with gr.Row():
            start_btn = gr.Button("Start download")

        log_output = gr.Textbox(label="Progress", lines=20, interactive=False)

        save_api_btn.click(fn=save_api_key, inputs=api_input, outputs=api_status)
        save_path_btn.click(fn=save_download_path, inputs=dl_path, outputs=path_status)
        start_btn.click(fn=start_download, inputs=[mode, max_pages, max_images], outputs=log_output)

    return demo


if __name__ == "__main__":
    app = build_ui()
    app.launch()
