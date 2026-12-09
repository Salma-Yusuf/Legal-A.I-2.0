
import os
from pathlib import Path

import torch
from dotenv import load_dotenv
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig
)

# ENVIRONMENT CONFIGURATION

CURRENT_DIR = Path(__file__).resolve().parent
ENV_FILE = CURRENT_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE)

HF_TOKEN = os.getenv("HF_TOKEN")

MODEL_NAME = "NCAIR1/N-ATLaS"


# DEVICE SELECTION
def get_device():
    """
    Use CUDA when a compatible NVIDIA GPU is available.
    Otherwise, use CPU.
    """

    if torch.cuda.is_available():
        print("CUDA GPU detected. Using GPU.")
        return "cuda"

    print("No CUDA GPU detected. Using CPU.")
    return "cpu"


# MODEL LOADING

def load_natlas_model():

    if not HF_TOKEN:
        raise EnvironmentError(
            "HF_TOKEN was not found. "
            "Check that your .env file exists "
            "inside the multilingual folder."
        )

    device = get_device()

    print("Loading N-ATLaS tokenizer...")

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        token=HF_TOKEN
    )

    # Use an appropriate computation type
    # for the selected device.
    if device == "cuda":
        compute_dtype = torch.float16
        device_map = "auto"
    else:
        compute_dtype = torch.float32
        device_map = "cpu"

    # 4-bit quantisation configuration
    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True
    )

    print(f"Loading N-ATLaS using {device.upper()}...")
    print("Applying 4-bit quantisation...")

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        quantization_config=quantization_config,
        device_map=device_map,
        token=HF_TOKEN
    )

    model.eval()

    print("N-ATLaS loaded successfully!")
    print(f"Execution device: {device.upper()}")

    return tokenizer, model
