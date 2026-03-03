import json
import re
import argparse
from pathlib import Path
import os

def parse_markdown_to_blocks(md_text):
    """Parses markdown text into an array of Blackitab content blocks."""
    blocks = []
    lines = md_text.split('\n')
    current_list = None
    current_numbered_list = None
    current_paragraph = []
    in_code_block = False
    code_content = []
    code_lang = ""

    def flush_paragraph():
        nonlocal current_paragraph
        if current_paragraph:
            text = " ".join(current_paragraph).strip()
            if text:
                blocks.append({"type": "paragraph", "text": text})
            current_paragraph = []

    for line in lines:
        line = line.strip()

        # Handle Code Blocks
        if line.startswith("```"):
            if in_code_block:
                # End of code block
                blocks.append({
                    "type": "code",
                    "language": code_lang,
                    "code": "\n".join(code_content)
                })
                in_code_block = False
                code_content = []
                code_lang = ""
            else:
                # Start of code block
                flush_paragraph()
                in_code_block = True
                code_lang = line[3:].strip()
            continue
            
        if in_code_block:
            code_content.append(line)
            continue

        # Handle Headings
        if line.startswith("#"):
            flush_paragraph()
            # Count the number of hashes to determine heading level (optional, treating all as heading)
            heading_text = line.lstrip('#').strip()
            blocks.append({
                "type": "heading",
                "text": heading_text
            })
            continue

        # Handle Unordered Lists (- or *)
        if line.startswith("- ") or line.startswith("* "):
            flush_paragraph()
            if current_numbered_list:
                blocks.append({"type": "numbered_list", "items": current_numbered_list})
                current_numbered_list = None
                
            if current_list is None:
                current_list = []
            
            # Remove the bullet and leading space
            list_item_text = line[2:].strip()
            current_list.append(list_item_text)
            continue
            
        # Handle Numbered Lists (1. )
        if re.match(r'^\d+\.\s', line):
            flush_paragraph()
            if current_list:
                blocks.append({"type": "list", "items": current_list})
                current_list = None
                
            if current_numbered_list is None:
                current_numbered_list = []
            
            # Remove the number, dot, and space (e.g., "1. ")
            list_item_text = re.sub(r'^\d+\.\s+', '', line).strip()
            current_numbered_list.append(list_item_text)
            continue

        # Image parsing could be added here if needed  (![alt](url))
        if re.match(r'^!\[.*?\]\(.*?\)$', line):
            flush_paragraph()
            match = re.match(r'^!\[(.*?)\]\((.*?)\)$', line)
            alt = match.group(1)
            src = match.group(2)
            blocks.append({
                "type": "image",
                "src": src,
                "alt": alt
            })
            continue

        # Empty line handling (flush any open structures)
        if not line:
            if current_list:
                blocks.append({"type": "list", "items": current_list})
                current_list = None
            if current_numbered_list:
                blocks.append({"type": "numbered_list", "items": current_numbered_list})
                current_numbered_list = None
            flush_paragraph()
            continue

        # If it's none of the above, it's part of a paragraph
        # If we were building a list, finalize it first
        if current_list:
            blocks.append({"type": "list", "items": current_list})
            current_list = None
        if current_numbered_list:
            blocks.append({"type": "numbered_list", "items": current_numbered_list})
            current_numbered_list = None
            
        current_paragraph.append(line)

    # Flush any remaining content at the end
    flush_paragraph()
    if current_list:
         blocks.append({"type": "list", "items": current_list})
    if current_numbered_list:
         blocks.append({"type": "numbered_list", "items": current_numbered_list})
         
    return blocks


def main():
    parser = argparse.ArgumentParser(description="Convert scraped Markdown (.md) to Blackitab JSON format")
    parser.add_argument("input_md", help="Path to the scraped markdown file")
    parser.add_argument("topic_id", help="The topic ID associated with this content (e.g., topic_dsa_1)")
    parser.add_argument("topic_title", help="The title of the topic")
    parser.add_argument("--output", "-o", default="blackitab_output.json", help="Output JSON file name")
    
    args = parser.parse_args()

    input_md_path = args.input_md.replace('\\\\', '\\')
    input_path_str = os.path.abspath(input_md_path)
    input_path = Path(input_path_str)
    if not input_path.exists():
        print(f"Error: File {input_path} not found.")
        return

    with open(input_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    blocks = parse_markdown_to_blocks(md_text)

    # Create the final structure expected by Blackitab
    final_output = {
        "_id": args.topic_id,
        "title": args.topic_title,
        "content": blocks
    }

    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(final_output, f, indent=2, ensure_ascii=False)

    print(f"✅ Successfully converted {len(blocks)} blocks into {args.output}")
    print("You can now import this JSON structure into your MongoDB database.")

if __name__ == "__main__":
    main()
