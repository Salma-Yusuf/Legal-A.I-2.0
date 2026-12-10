
from datetime import datetime


# PROMPT FORMATTING

def format_text_for_inference(messages, tokenizer):

    current_date = datetime.now().strftime("%d %b %Y")

    text = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=False,
        date_string=current_date
    )

    return text


# TEXT GENERATION

def generate_text(messages, tokenizer, model, max_new_tokens=700):

    prompt = format_text_for_inference(messages, tokenizer)

    # Tokenizing the prompt
    input_tokens = tokenizer(
        prompt,
        return_tensors="pt",
        add_special_tokens=False
    )

    # Determining where the model is running
    device = model.device

    input_tokens = input_tokens.to(device)

    # Generating output
    with __import__("torch").inference_mode():

        outputs = model.generate(
            **input_tokens,
            max_new_tokens=max_new_tokens,
            use_cache=True,
            repetition_penalty=1.12,
            do_sample=False
        )

    # Removing the original prompt from the output
    generated_tokens = outputs[
        0,
        input_tokens["input_ids"].shape[1]:
    ]

    result = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True
    )

    return result.strip()


# TRANSLATING TO ENGLISH

def translate_to_english(
    text,
    source_language,
    tokenizer,
    model,
    search_glossary
):

    glossary_matches = search_glossary(
        text,
        max_results=8
    )

    glossary_context = "\n".join(
        [
            f"- {item['term']}: {item['meaning']} "
            f"(Source: {item['document']})"
            for item in glossary_matches
        ]
    )

    if not glossary_context:
        glossary_context = (
            "No directly relevant glossary definitions found."
        )

    messages = [
        {
            "role": "system",
            "content": f"""
You are a professional Nigerian legal translator.

Translate the user's {source_language} text into English.

Use the glossary definitions below when relevant:

{glossary_context}

Translation rules:
1. Preserve the original legal meaning.
2. Do not summarise or omit information.
3. Preserve legal terminology accurately.
4. Do not invent information.
5. Return only the English translation.
"""
        },
        {
            "role": "user",
            "content": text
        }
    ]

    return generate_text(
        messages,
        tokenizer,
        model,
        max_new_tokens=700
    )

# TRANSLATING FROM ENGLISH

def translate_from_english(
    text,
    target_language,
    tokenizer,
    model,
    search_glossary
):

    glossary_matches = search_glossary(
        text,
        max_results=8
    )

    glossary_context = "\n".join(
        [
            f"- {item['term']}: {item['meaning']}"
            for item in glossary_matches
        ]
    )

    if not glossary_context:
        glossary_context = (
            "No directly relevant glossary definitions found."
        )

    messages = [
        {
            "role": "system",
            "content": f"""
You are a professional Nigerian legal translator.

Translate the following English legal response into {target_language}.

Use these glossary definitions when relevant:

{glossary_context}

Translation rules:
1. Preserve the complete legal meaning.
2. Do not summarise or omit information.
3. Preserve legal terminology accurately.
4. Do not invent information.
5. Preserve disclaimers and other important information.
6. Return only the translated response.
"""
        },
        {
            "role": "user",
            "content": text
        }
    ]

    return generate_text(
        messages,
        tokenizer,
        model,
        max_new_tokens=700
    )
