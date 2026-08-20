# Rule: Zero-Placeholder Enforcement

- If any line contains "TODO", "FIXME", or "placeholder", trigger a non-zero exit code.
- This rule is NON-NEGOTIABLE.
- All code must include full implementation of error-handling branches.
- If a function is incomplete, output a "COMPILATION_HALT" artifact instead of a partial solution.
