# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a learning repository for exploring the Claude API and Anthropic SDK through Jupyter notebooks. It includes:
- Basic Claude API usage and conversation patterns
- Prompt engineering and evaluation frameworks
- Tool use and schema definitions
- Cost tracking and analysis

## Dependencies & Setup

**Required packages:**
```
anthropic>=0.99.0
python-dotenv>=1.2.2
```

**Install:**
```bash
pip install anthropic python-dotenv
```

**Environment:**
- Requires `ANTHROPIC_API_KEY` in `.env` file (currently using claude-haiku-4-5 model)
- Load with: `load_dotenv()` at the start of notebooks

## Running Notebooks

All work happens in Jupyter notebooks (`.ipynb` files). To run:
1. Ensure dependencies are installed
2. Load environment: `load_dotenv()`
3. Initialize client: `client = Anthropic()` and set `model = "claude-haiku-4-5"`
4. Use the helper functions for message management (see below)

## Common Patterns

### Message Management Helper Functions
All notebooks use this standard pattern for conversation management:

```python
def add_user_message(messages, text):
    messages.append({"role": "user", "content": text})

def add_assistant_message(messages, text):
    messages.append({"role": "assistant", "content": text})

def chat(messages, system=None, temperature=1.0, stop_sequences=[]):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "temperature": temperature,
        "stop_sequences": stop_sequences,
    }
    if system:
        params["system"] = system
    message = client.messages.create(**params)
    return message.content[0].text
```

Key parameters:
- `temperature`: 0.0 for deterministic output, 1.0+ for creative output
- `stop_sequences`: Array of strings that halt generation (useful for structured outputs like JSON/code)
- `system`: Optional system prompt to guide behavior

### Prompt Evaluation Framework
The `PromptEvaluator` class in `001_prompting.ipynb` provides:
- **Dataset generation**: Creates diverse test cases for a given task with `generate_dataset()`
- **Concurrent execution**: Uses ThreadPoolExecutor for parallel test case generation/evaluation
- **HTML reporting**: Generates styled HTML reports of results with scores, criteria, outputs, and reasoning

Key usage:
```python
evaluator = PromptEvaluator(max_concurrent_tasks=3)  # Adjust for rate limits
dataset = evaluator.generate_dataset(
    task_description="...",
    prompt_inputs_spec={"key": "description", ...},
    num_cases=3,
    output_file="dataset.json"
)
results = evaluator.run_evaluation(run_prompt_function, "dataset.json")
```

### Tool Schemas
Tool definitions follow Claude's schema format with:
- `name`: Tool identifier
- `description`: Detailed explanation of what the tool does
- `input_schema`: JSON Schema defining required parameters

See `001_tools.ipynb` for examples of well-documented tools.

## File Organization

- **`001_requests.ipynb`**: Basic API usage, chat loops, temperature/system prompt effects
- **`001_prompting.ipynb`**: Prompt evaluation framework with test case generation and grading pipeline
- **`001_tools.ipynb`**: Tool definitions and schemas (datetime utilities, reminders, batch operations)
- **`001_prompt_evals.ipynb`**: Dataset generation and evaluation for code-related tasks (Python, JSON, regex)
- **`zzz_claude_costs.ipynb`**: Cost tracking and analysis
- **`dataset.json`**: Generated test cases for evaluation
- **`output.json`** / **`output.html`**: Evaluation results and reports
- **`.env`**: API key (do not commit)

## Key Architectural Notes

1. **Concurrent test execution**: The evaluation framework uses `concurrent.futures.ThreadPoolExecutor` to parallelize test case generation and grading. Adjust `max_concurrent_tasks` carefully to avoid rate limit errors.

2. **Stop sequences for structured output**: When prompting for JSON, code, or regex, use `stop_sequences=["```"]` to cleanly terminate code blocks without needing the closing fence.

3. **Test case structure**: Test cases have `prompt_inputs` (dict of input variables) and `solution_criteria` (list of 1-4 evaluation criteria). This keeps grading focused and reproducible.

4. **Grading philosophy**: The evaluation framework uses model-based grading with JSON output, allowing flexible, context-aware evaluation. Syntax validation is separate (AST parsing for Python, `re.compile()` for regex, `json.loads()` for JSON).

5. **Model choice**: Currently using `claude-haiku-4-5` for cost efficiency. For more complex reasoning (especially in evaluation/grading), consider upgrading to `claude-opus-4-7` or `claude-sonnet-4-6`.

## Common Modifications

**Change model**: Update the `model` variable (e.g., `model = "claude-opus-4-7"`)

**Adjust max tokens**: Modify the `max_tokens` parameter in the `chat()` function

**Parallel concurrency**: Adjust `PromptEvaluator(max_concurrent_tasks=N)` based on API rate limits

**Cost tracking**: Review `zzz_claude_costs.ipynb` for usage analysis patterns
