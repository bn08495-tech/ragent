# ragent

A terminal search agent powered by TinyFish Search API and OpenRouter LLM.

## Features

- **Smart Search** - Auto-refines queries for better results
- **12 Free Models** - All models are free on OpenRouter
- **File Operations** - Attach, read, and edit files
- **Reports** - Generate search reports as .txt files
- **Tab Autocomplete** - Commands and file paths
- **Command History** - Persists between sessions

## Install

```bash
git clone https://github.com/YOUR_USERNAME/ragent.git
cd ragent
pip install -r requirements.txt
```

## Setup

1. Get a free TinyFish API key: https://agent.tinyfish.ai/api-keys
2. Get a free OpenRouter API key: https://openrouter.ai/keys
3. Create `.env` file:

```bash
cp .env.example .env
```

4. Edit `.env` with your keys:

```
TINYFISH_API_KEY=your_key_here
OPENROUTER_API_KEY=your_key_here
```

## Usage

```bash
ragent
```

### Commands

| Command | Description |
|---------|-------------|
| `<any text>` | Smart search (auto-refine) |
| `/search <query>` | Explicit web search |
| `/ask <question>` | Follow-up question |
| `/model` | Switch LLM model |
| `/model list` | List available models |
| `/attach <file>` | Attach file as context |
| `/files` | List attached files |
| `/read <file>` | View file contents |
| `/report [name]` | Generate report.txt |
| `/history` | Search history |
| `/settings` | View settings |
| `/clear` | Clear screen |
| `/reset` | Reset session |
| `/help` | Show all commands |
| `exit` | Quit |

### Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `Tab` | Autocomplete commands |
| `Up/Down` | Navigate history |
| `Ctrl+C` | Exit |

## Available Models (All Free)

| Model | Name |
|-------|------|
| `deepseek/v4-flash:free` | DeepSeek V4 Flash (default) |
| `qwen/qwen3-coder:free` | Qwen3 Coder |
| `openai/gpt-oss-120b:free` | GPT-OSS 120B |
| `openai/gpt-oss-20b:free` | GPT-OSS 20B |
| `meta/llama-3.3-70b:free` | Llama 3.3 70B |
| `google/gemma-4-31b:free` | Gemma 4 31B |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | Nemotron 3 Ultra 550B |
| `nvidia/nemotron-3-super:free` | Nemotron 3 Super |
| `nvidia/nemotron-nano-2-vl:free` | Nemotron Nano 2 VL |
| `cohere/north-mini-code:free` | Cohere North Mini Code |
| `poolside/laguna-xs-2.1:free` | Poolside Laguna XS 2.1 |
| `openrouter/free` | OpenRouter Auto (Free) |

## Project Structure

```
ragent/
├── ragent.py            # Main application
├── tinyfish_client.py   # TinyFish Search API
├── openrouter_client.py # OpenRouter LLM client
├── tui/                 # UI components (legacy)
├── session/             # Session management
├── .env.example         # API key template
├── requirements.txt     # Python dependencies
└── README.md
```

## License

MIT
