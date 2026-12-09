AI test-case generator

Problem: QA engineers spend hours turning requirements into test cases, and vague requirements slip through until late.
What it does: Paste requirements or user stories. Get a structured test suite (positive, negative, boundary, security) traced back to each requirement, plus a list of questions to raise with the client. Export to Excel.

[ Run  ]

From the repository root: `start_testgen.bat` (Windows, local Ollama), or:

```bash
pip install -r requirements.txt openai
python -m streamlit run qa-test-generator/app.py
```

Model settings are in the root `README.md`. With no model configured the app runs in a rule-based **demo mode** (not AI).

[ How it works ]

```
requirements -> prompt (QA role, rules, JSON schema) -> LLM -> parsed JSON -> table / Excel
```

- `testgen.py`: prompt, JSON schema, and the offline demo fallback.
- `export.py`: formatted Excel with a **Review** dropdown column and a **Summary** sheet that counts reviews with formulas.
- `app.py`: Streamlit interface. Shared model connection lives in `../common/llm.py`.

[ Quality review method ]

1. Generate cases for your requirements and download the Excel file.
2. In the **Review** column, mark each case: *Useful*, *Needs edit*, or *Wrong or duplicate*.
3. Open the **Summary** sheet for the counts and percentages.
4. Check the **Questions for client** sheet: did it catch vague wording and missing limits?

[ Results (fill in after a real run) ]

> Model: ___ (run locally with Ollama). Requirements tested: ___. Cases generated: ___.
> Useful: ___ %, needed edits: ___ %, wrong or duplicate: ___ %.
> What worked: ___. What did not: ___.

[ Design choices ]

- Every case must cite its requirement, and the prompt forbids inventing features.
- Vague wording and missing limits become questions, not guesses.
- Output is a fixed JSON schema, so it can be validated and exported.
- Outputs are drafts for a QA engineer. The interface says so.
- Nothing is stored. Input goes only to the model you configure (local Ollama by default here).

[ Limits ]

- Evaluated by hand on a small set, not at scale.
- No Jira, TestRail or Azure DevOps integration; Excel is the stand-in.
- Long requirement documents should be split into chunks.
