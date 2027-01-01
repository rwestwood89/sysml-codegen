# sysml-codegen

Parse SysML v2 models, resolve their modeled occurrences, and emit executable Python packages for TEAx. Both live models and sealed v6 snapshots use the same exact elaboration and projection authority. Unsupported model forms refuse with diagnostics. It also ships the study layer, which runs parameter studies over those packages (see [The study layer](#the-study-layer)).

## Installation

Live model checks require the SysIDE adapter in agentic-mbse revision `4451149c` or a later revision that includes the same action, state, binding connector, port and item types.

From this repository, with `agentic-mbse` checked out beside it:

```bash
uv pip install -e ../agentic-mbse
uv pip install -e ".[dev]"
```

With pip, use the same relative paths: `pip install -e ../agentic-mbse` and `pip install -e ".[dev]"`. Live parsing and snapshot capture require a valid `SYSIDE_LICENSE_KEY`.

## Generation

```bash
# Live models: needs a SysIDE license.
uv run sysml-codegen generate --models path/to/models --output path/to/output --package-name my_package

# Capture once with the license, then generate without it.
uv run sysml-codegen snapshot --models path/to/models --output path/to/instance_graph_snapshot.json
uv run sysml-codegen generate --from-snapshot path/to/instance_graph_snapshot.json --output path/to/output --package-name my_package
```

The generated package includes schemas, input JSON, module wrappers, implementations, pipeline YAML, and semantic/physical contracts. Preserve completed implementations with `--overwrite --preserve-handwritten`; use `--smart-regen` for signature-aware regeneration. Units written on values remain parser facts; declaration comments are human documentation and do not supply generated units.

## Did the generator account for each assignment?

```bash
uv run sysml-codegen source-values --models tests/fixtures/default_count/c_dotted_count
```

The [live value comparison](.project/research/20261231-calculation-coverage.md#reconcile-feature-values) finds five feature assignments and three expression operands in this model. One assignment to the cell capacity has three effective occurrences. The dotted assignment replaces the original count. Inspect each row’s records to distinguish active inputs, inactive values, superseded writes, manual calculations and descriptive strings. A value in an omitted behavior is marked separately.

The command prints `source-values/1` and exits 1 for unexplained values or disagreement between the parser views. Live checks, generation and new snapshot capture [stop on the same differences](.project/research/20261231-calculation-coverage.md#apply-the-comparison-before-accepting-a-graph). The inspection command still shows the offending rows. Earlier errors stop before a report exists. For example, an unnamed scalar assignment now reports its owning part and line. Give it a name. Generation refuses an assignment nested in a structured attribute on an instantiated part or package because its member value would be lost. Give that field its own scalar attribute.

The [target check](.project/research/20261231-calculation-coverage.md#check-each-effective-attribute-occurrence) requires one effective writer for each valued attribute occurrence. The example above has six targets, including three separate cell capacities. Check `targets.issues` even when the two counts agree. Moving one record to a second cell can keep the total unchanged.

The separate [results section](.project/research/20261231-calculation-coverage.md#reconcile-result-expressions) counts result expressions and lists the checks using each predicate. An unused constraint definition can have no checks. A missing occurrence or a changed predicate makes the command fail. For calculations, put the expression on a named output such as `return total : Real = a + b;`. A trailing expression after the declaration has no supported output channel.

## Which attribute value wins?

```bash
uv run sysml-codegen attribute-writes --models tests/fixtures/default_count/c_dotted_count
```

The [example model](tests/fixtures/default_count/c_dotted_count/model.sysml) declares a default count of two. The car replaces it with three. The JSON on standard output links each superseded write to the source that wins for that occurrence. Look for `sets_count` and the three distinct cell capacities. The command needs live source and SysIDE. A failed model produces diagnostics on standard error and exits with status 1.

Each row names a source file, line, owner and attribute. A write from a part with no instances is `inactive`. An `effective` row lists the graph node, literal value where applicable and immediate readers. A `superseded` row shares the target node with its effective writer. A result can have no readers. Without options the command returns `attribute-writes/1` and stops at elaboration.

## Which values reach a selected output?

```bash
uv run sysml-codegen attribute-writes --models tests/fixtures/default_count/c_dotted_count --project
uv run sysml-codegen attribute-writes --models tests/fixtures/default_count/c_dotted_count --target cdc__car__pack__total__total
```

Both forms return `attribute-writes/2`. Find a channel in `modules[].outputs`, then pass it as a target. Repeat `--target` to combine selections. Each module lists its inputs, including literal bindings and library defaults, and whether it belongs to the selection. The generator includes the checks needed for the constraint report even if they use other calculations.

Live generation checks the Python names of intermediate assignments and outputs read by later equations. If `'load-high'` and `load_high` would both resolve to the same local or input, rename one in the source. Rebuild older snapshots to apply the [calculation name check](.project/research/20261231-calculation-coverage.md#calculation-local-names).

Add `--calculation-inputs` with or without a target for `attribute-writes/3`. Each record in `calculation_inputs` locates the authored input and distinguishes a binding, a definition default, a required input, a blank declaration or an inactive or superseded usage input. An effective row includes the projected binding. A superseded row identifies the replacement usage. See [the source checks and limits](.project/research/20261231-calculation-coverage.md#calculation-input-sources).

Use `--definition-defaults` for `attribute-writes/4`. It includes the previous input report and a `definition_defaults` list. Each declared calculation input default links to all effective ports by declaration ID, including overrides. An empty list of uses means it reaches no effective port. See [the report and integer precision checks](.project/research/20261231-calculation-coverage.md#defaults-on-calculation-definitions).

Use `--calculation-members` for `attribute-writes/5`. It adds the [calculation member report](.project/research/20261231-calculation-coverage.md#calculation-members). Look for inputs and intermediate values with `reaches_output` set to false. For a bound input, `same_source_checks` identifies constraints using that same parameter or channel. Check each occurrence's selection before interpreting its compiler plan.

The [live calculation check](.project/research/20261231-calculation-coverage.md#check-the-authored-calculation-before-compilation) includes named, typed reference locals with values. Write each result expression once on its declaration and use separate input and output ports. Rebuild older snapshots from source to apply this check.

Use standalone calculation definitions. [Explicit calculation specialization](.project/research/20261231-calculation-coverage.md#explicit-calculation-specialization) can hide inherited outputs, so live generation refuses it. Parts can still inherit a calculation usage.

Use `sysml-codegen constraint-inputs --models PATH` to trace checks. The [constraint report](.project/research/20261231-calculation-coverage.md#constraint-inputs) lists every constraint usage, including those with no instances, and connects each assessed input to its source and any declared default. Repeat `--target OUTPUT` to mark a selection.

Use `uv run sysml-codegen membership-lists --models tests/fixtures/membership_list/list_with_subsets` to see which server occurrences correspond to a written list. The [live membership report](.project/research/20261231-calculation-coverage.md#membership-lists) shows the source and effective declaration, including replacements and lists without instances. Any unmatched entry stops the command before it prints JSON.

On effective writes, `projection` shows what the value becomes. The three capacities are selected parameters. The count controls how many cells exist, so it has `sets_count: true` and `role: no_parameter`. The energy alias names an output. Input aliases share their target's parameter and report whether that target is selected. See [report limits](.project/research/20261231-calculation-coverage.md#trace-a-selection). Run `check` separately for package readiness.

## The study layer

sysml-codegen also ships the study layer: a `run-study` skill for Claude Code and Codex, a study-policy template, and the tools a study calls. A project that generates a package with sysml-codegen and runs it with teax can run a parameter study on it, from intake to a committed record. For each package it studies, the project writes five pieces: an annex, a study-package manifest, an axis declaration, a route and an oracle (the installed runbook's "What a package annex supplies" says what each holds). Nothing else is copied in.

Install it at the project root:

```bash
uv run sysml-codegen install-commands .          # --assistant claude|codex|both (default both), --list, --force
```

It writes four things:

- `.agents/skills/run-study/`: the skill, its runbook, the record and annex templates, and the integration guide, with a `.claude/skills/run-study` link for Claude Code;
- `.claude/commands/teax-completion.md`, for Claude Code;
- `modeling_project/STUDY_POLICY.md`, from the policy template;
- `.sysml-codegen/install.json`, the install manifest. Commit it with the rest.

**Who owns what.** The skill files and the command are managed. A re-install refreshes an unmodified file and keeps an edited one (at a terminal it asks); `--force` replaces it. The study policy is the project's document: it is created once, and only `--force` writes it again. The installer is agentic-mbse's, on sysml-codegen's own manifest, so `agentic-mbse init` and `install-commands` leave each other's files alone, in either order.

**agentic-mbse revision.** `install-commands` needs agentic-mbse's installer API `installer/v1`, which first ships in agentic-mbse revision `d42c8b9`. It checks this before it writes anything and refuses with exit 1, naming that revision, when the installed agentic-mbse lacks it. No other command needs it.

**The tools.** Each runs as `sysml-codegen study <tool>`, or as `python -m sysml_codegen.study.<tool>`. The module spelling for `check-record` is `check_record`.

```bash
uv run sysml-codegen study indicators --package DIR --manifest FILE --groups FILE
uv run sysml-codegen study preflight gates --package DIR --manifest FILE --groups FILE --identity FILE --baseline-result FILE
uv run sysml-codegen study preflight clean --package DIR
uv run sysml-codegen study verify --package DIR --manifest FILE --identity FILE --store FILE
uv run sysml-codegen study check-record DIRECTORY
uv run sysml-codegen study integrate ...     # see the installed integration-guide.md
```

Check a study from its directory with `uv run sysml-codegen study check-record`. Use `--findings-only` before snapshot creation or `--check-files` to also verify listed result bytes. This read-only command needs no live package or TEAx installation. It reports counts on success and names inconsistent references on standard error.

The installed runbook's "The tools" section gives every form, and `integration-guide.md` documents `integrate` and the `[tool.sysml-codegen.integrate]` table it reads from the project's `pyproject.toml`.

- **teax.** `verify` and `integrate` need teax's `simkit` importable. Set `TEAX_SIMKIT_PATH` to the simkit root, the directory that holds `simkit/`. `integrate` reads the teax revision there.
- **The project root.** Every path a study document cites is relative to the project root: `SYSML_CODEGEN_PROJECT_ROOT` when it is set, and otherwise the git work tree that contains `--package`. A tool refuses with exit 2, writing nothing, when the package is in no work tree and the variable is unset, or when the working directory is inside a different work tree from the package. In a monorepo whose top level is not the modeling project, set the variable.

## Development

```bash
uv run --extra dev pytest tests/
uv run --extra dev mypy src/
uv run --extra dev ruff check src/
```

The default suite excludes the real-TEAx lane. Full licensed acceptance requires zero license skips; a green unlicensed subset is not a full validation result. See [CLAUDE.md](CLAUDE.md) for environment commands and [the architecture overview](docs/architecture/overview.md) for the generation route.

The real-TEAx lane (`pytest tests/execution/ -m execution`) needs TEAx's evidence schema v3 numeric-publication capability. Numeric single-output and multi-output values must reach study evidence under their existing exit keys, including dependent arithmetic and reopened-study checks. Boolean values retain numeric 0/1 representation; structured constraint outputs are excluded from numeric evidence.

Bind immutable dependencies with `CODEGEN_EXECUTION_PROVENANCE` and `TEAX_SIMKIT_PATH` as required by [the execution fixture](tests/execution/conftest.py). Live tests also need the license. Evidence schema v3 starts a new study lineage; querying an old store cannot restore omitted values. The runtime fix changes no generated-package representation.

## Dependencies and license

`agentic-mbse` supplies the SysIDE adapter, neutral model facts and the installer `install-commands` uses; Jinja2 renders templates; Pydantic defines schemas; PyYAML writes pipeline configuration. MIT license.
