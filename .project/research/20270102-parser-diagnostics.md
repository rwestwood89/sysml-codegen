# Preserve the parser's own diagnostic in a refusal

On 2 January the [reader comparison](20270102-reader-outputs.md) exposed five negative examples where SysIDE 0.11.0 refuses to load the model before a generator rule is reached. Preserve that fact in the machine-readable answer. Do not give an unexecuted generator check credit for catching the error.

## Read the record

For a load failure with diagnostics, the [structured log record](../../src/sysml_codegen/cli/refusal.py) carries a ParsingRefusal. It keeps the PARSING kind and empty generator items. Read its issues in display order. Each supplies a parser code, portable file name, line and column when available. Missing fields stay empty. The omitted count covers diagnostics beyond the first five. The existing message retains the parser text, truncation and location formatting. Load failures without diagnostics keep the old plain record.

The public exception also exposes issues and omitted. The two loading routes use the same conversion, with the original manifest referent substituted for a staged path. The [tests](../../tests/unit/test_parser_issues.py) check the path substitution, both refusal conversions, missing locations, omitted count and the existing answer on an unavailable reader. The check and generate commands return the same error code the installed reader displays. In the malformed test model, SysIDE 0.8.4 calls the error parsing-error and 0.11.0 calls it syntax-error.

## Why so many tests failed under the candidate

A cached function normally caches only a successful return. Each of 705 tests was starting the scan of all generator witnesses again, then failing when the first parser refusal had no generator code. Record all such cases in a single scan. Cache only their names and descriptions alongside the observations. Every request for the matrix still fails if any case is incomplete. No partial matrix is published.

The 0.11.0 trial used the 22 fresh captures described in the reader comparison. At c21f615a it reported 9,251 passes, 16 skips, 1,001 failures and 137 errors in the default set. The 705 shared scan failures listed the same five cases. Other failures include further output-name conflicts in models without committed snapshots and a station regeneration mismatch. Two failures concerned the spelling of the installed parser code in the new test itself. After changing that test to require exact agreement between structured and displayed codes, the 16 command and diagnostic tests passed with both readers. This was a focused rerun. Keep the release pin unchanged.

With 0.8.4, 10,394 default tests passed and 11 skipped at c21f615a. The 208 execution tests passed separately with agentic-mbse b8f62e20 and TEAx e9b94110. The last change affects only the test assertion and documentation.
