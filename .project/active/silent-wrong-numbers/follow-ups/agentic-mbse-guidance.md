# Follow-up for agentic-mbse: guidance corrections after silent-wrong-numbers

**What this is.** agentic-mbse's guidance describes the generator's old behaviour for four shapes this item changed. Each passage below is quoted as it stands at agentic-mbse `b719f14d`, followed by the text it should say once sysml-codegen's `silent-wrong-numbers` branch is merged. agentic-mbse was not edited from this branch. Apply these after the merge, not before: until then the old text is still true of main.

**When applying.** Several passages carry `@tool-example` or `@positional-example` markers that agentic-mbse's tests run. The replacements below add no new code blocks, but run agentic-mbse's test suite after applying. The behaviour each replacement states is pinned in sysml-codegen by the test or case named after it.

## 1. Part counts read every override (Phase 3)

The generator now reads a count from the same writer as the attribute's value: a part usage's override, then a specializing definition's, then the default. The `attribute` keyword makes no difference. A dotted override of the count is read too. Two overrides with no order between them are refused.

Pinned by `tests/execution/test_default_count_teax.py` (6 models, 3 cells each) and case `count-writers__two_dotted_writers`.

### 1a. `project_templates/MODELING_GUIDE.md.template:109` and `skills/sysml-conventions/SKILL.md:134` (same paragraph, under "2. Part multiplicities are exact")

Now: "Give the count attribute a fixed value (`= 3`) when it never changes. To vary it, give the base a default (`attribute cell_count : Integer default 2;`) and override it in a specializing part def with the `attribute` keyword: `attribute :>> cell_count = 3;` (or `default 3`) builds three parts. Two overrides build the default count (two parts) and nothing warns you: one written without the keyword (`:>> cell_count = 3;`), and any override in a part usage. A base written with `= 2` cannot be overridden at all; the parser refuses the override."

Should say: "Give the count attribute a fixed value (`= 3`) when it never changes. To vary it, give the base a default (`attribute cell_count : Integer default 2;`) and override it where you need another count: in a part usage (`part pack : Pack { :>> cell_count = 3; }`), in a specializing part def (`:>> cell_count = 3;`, with or without the `attribute` keyword), or with a dotted override from an outer part (`:>> pack.cell_count = 3;`). Each builds three parts. If two overrides reach one count and neither is more specific than the other (for example two dotted overrides from different parts), the generator refuses the model and names both. A base written with `= 2` cannot be overridden at all; the parser refuses the override."

The heading and the sentence before it ("Give a fixed count … not an attribute declared at package level") stay as they are: a count attribute declared outside the owning part def is still refused.

### 1b. `docs/patterns/adr002-calculations.md:165`

Now (last three sentences of the paragraph): "To vary the count, give the base a default (`attribute cell_count : Integer default 2;`) and override it in a specializing part def with the `attribute` keyword (`attribute :>> cell_count = 3;` or `default 3`): that builds three parts. An override written without the keyword (`:>> cell_count = 3;`), or any override in a part usage, builds the default count with no warning. A base written with `= 2` cannot be overridden; the parser refuses the override."

Should say: "To vary the count, give the base a default (`attribute cell_count : Integer default 2;`) and override it in a part usage, a specializing part def or a dotted override (`:>> cell_count = 3;`, keyword or not): that builds three parts. Two overrides of one count with no order between them are refused. A base written with `= 2` cannot be overridden; the parser refuses the override."

### 1c. `docs/patterns/mbse-concepts.md:205-215`

Now: the example's comment "`:>> child_count = 3;  // parses, but the generator still builds 2 children`" and the paragraph "The second form parses and the generator builds it, but it builds the default count (two) and ignores the redefinition, with no warning. To vary the count, override it in a specializing part def with the `attribute` keyword (`attribute :>> child_count = 3;`), which builds three; without the keyword it also builds the default. An attribute declared at package level (`[N]` with `N` outside the part def) is refused."

Should say: comment "`:>> child_count = 3;  // builds 3 children`", and "The second form builds three children: the usage's override sets the count, as it sets any other value. An override in a specializing part def works the same way, with or without the `attribute` keyword. An attribute declared at package level (`[N]` with `N` outside the part def) is refused." This passage is not in the spec's list; it repeats the same wrong statement.

## 2. Dotted overrides keep any right-hand side (Phase 2)

`:>> inner.x = q * 2.0` now builds 16 when `q` is 8, and `:>> inner.x = -5.0` builds -5. The right-hand side is read in the scope of the part that writes the dotted override (`h` in `part h : Host { :>> inner.x = q * 2.0; }`), not from inside `inner`. Two overrides of one target with no order between them are refused: two dotted overrides from different places, a dotted override under an outer block override of the same target, and the reverse.

Pinned by `tests/execution/test_dotted_override_teax.py` (16 tests) and cases `deep-override__two_dotted_writers__*`, `deep-override__dotted_under_outer_block`, `deep-override__block_under_outer_dotted`.

The dotted form and the block form are not interchangeable when `inner` has a feature of the same name as one on the right. `part h : Host { :>> inner.x = q * 2.0; }` reads `h.q`; `part h : Host { part :>> inner { :>> x = q * 2.0; } }` reads `inner.q` if `inner` has one. The fixtures `d_shadow_dotted` (16/32) and `d_shadow_block` (200/400) show it. Guidance that used to send modellers from the dotted form to the block form should drop that advice, and say which `q` each form reads.

### 2a. `project_templates/MODELING_GUIDE.md.template:235` and `skills/sysml-conventions/SKILL.md:302` ("Value overrides")

Now (from the third sentence): "A dotted override (`:>> inner.x = …`) keeps only a plain literal: an expression, or even `-5.0`, is ignored and the generated package uses the base value, with no warning. For anything other than a plain literal, use the block form, `part :>> inner { :>> x = q * 2.0; }`. Part counts follow different rules (see part multiplicities above)."

Should say: "A dotted override (`:>> inner.x = q * 2.0;`) takes any right-hand side, and reads its names from the part that writes it, not from inside `inner`; the block form (`part :>> inner { :>> x = q * 2.0; }`) reads them from inside `inner`, so the two differ when `inner` has its own `q`. Two overrides of one feature where neither is more specific (for example a dotted override and a block override of the same `x` from different levels) are refused. Part counts follow the same rules (see part multiplicities above)."

### 2b. `docs/patterns/semantic-operators.md:135-159`

- Heading "Value-carrying redefinition: any form works, except dotted expressions" should become "Value-carrying redefinition: any form works".
- The paragraph "**A dotted override keeps only a plain literal.** … Use the block form instead, which keeps any right-hand side:" and its example should become: "**A dotted override keeps any right-hand side.** `:>> nested.gain = other * 3.0` and `:>> nested.gain = -3.0` build, the same as a literal. The dotted form reads `other` from the part that writes it; the block form `part :>> nested { :>> gain = other * 3.0; }` reads it from inside `nested`. They give different numbers when `nested` has its own `other`. Two overrides of one feature where neither is more specific are refused by name." The example can keep both lines, with both comments saying "kept".
- "Part counts follow different rules: only an `attribute :>>` override in a specializing part def changes a count (MODELING_GUIDE.md, part multiplicities)." should become "Part counts follow the same rules (MODELING_GUIDE.md, part multiplicities)."
- The evidence line should add the sysml-codegen merge commit of `silent-wrong-numbers` and its fixtures `tests/fixtures/dotted_override/`.

### 2c. `docs/patterns/plant-idiom.md:335`

Now: "**A dotted override propagates only a plain literal.** `:>> chamber.cost_per_unit = 7.0` (shape c) is kept; with an expression or a negative number on the right it is ignored, and the consumer reads the base value with no warning. Shapes b and d keep an expression too; shape a with an expression has not been probed. See semantic-operators.md."

Should say: "**A dotted override propagates any right-hand side** (shape c), read from the part that writes it. Shapes b and d keep an expression too; shape a with an expression has not been probed. See semantic-operators.md." This passage is not in the spec's list.

## 3. Calc inputs bind the parameter SysIDE resolves (Phases 6 and 7)

The generator now binds each calc input to the parameter SysIDE says it redefines, and names the generated input after that parameter. Three shapes are refused with `SI_BINDING_AMBIGUOUS`, every such input reported in one run:

- an input written without `:>>` whose name differs from the parameter at its position (`in b = small; in a = big;`, `in x = big; in y = small;`): `elaboration_calc_input_name_not_formal`. The message names the parameter SysIDE binds and gives both forms: `in a = small;` to bind by position, `in :>> b = small;` to bind by name;
- two inputs on one parameter (`in :>> b = small; in a = big;`, `in a = big; in :>> a = small;`): `elaboration_calc_input_formal_repeated`;
- an input without `:>>` past the definition's last parameter: `elaboration_calc_input_past_last_formal`.

Renaming with `redefines` (`in y redefines b = small; in x redefines a = big;`) now builds, and gives SysIDE's number (7 for `r = a - b`). On main it crashed at run with `'SubInput' object has no attribute 'a'`.

Pinned by `tests/execution/test_calc_input_formal_teax.py` (`p_explicit_rename`, `p_inorder`, `positional_byname`, all 7), `tests/conformance/test_calc_input_name_message.py`, and cases `calc-input-formal__*`.

If the owner reverts Phase 7 (build by position), the first refusal goes away: unprefixed inputs build by position, as SysIDE reads them. The rest of this section still holds.

### 3a. `project_templates/MODELING_GUIDE.md.template:233` ("Calculation input order"), `skills/sysml-conventions/SKILL.md:300`, and the table row at `skills/sysml-conventions/SKILL.md:199`

Now: "an input without `:>>` or `redefines` binds to the definition's parameter at the same position, not by name, so correctly named inputs written out of order swap silently. Bind by name (`in :>> radius_in = radius;`) or keep the definition's order; rename on purpose with `redefines`. Validate level 2 reports it as `L2_POSITIONAL_BINDING`."

Should say: "an input without `:>>` or `redefines` binds to the definition's parameter at the same position, not by name. If its name differs from that parameter's, the code generator refuses the model (`SI_BINDING_AMBIGUOUS`) and says which parameter it would bind; validate level 2 reports it as `L2_POSITIONAL_BINDING`. Bind by name (`in :>> radius_in = radius;`), keep the definition's order and names, or rename on purpose with `redefines` (`in r redefines radius_in = radius;`). Bind each parameter once." The words "swap silently" go: the generator no longer builds the swap. The table row at `:199` should change the same way ("swap silently" becomes "are refused by the generator").

### 3b. `docs/patterns/semantic-hazards.md`, "Positional input binding" (`:8-150`)

Not in the spec's list, but it is what the guide's `:236` link points to, and one of its sections becomes false.

- "The two execution routes disagree, for calculation usages" (`:48-59`): the table's generated column (7 for the reversed inputs) describes sysml-codegen `b5663c07`. After the merge, the generated route refuses the reversed, unprefixed case, so the routes no longer give different numbers for it. Keep the section as history with its commit, and add: "From sysml-codegen `<merge commit>`, the generator refuses an unprefixed input whose name differs from the parameter at its position, and builds a `redefines` rename with SysIDE's number." Its last paragraph (constraints) stays.
- "How to write it safely" (`:61-84`) stays true; the `renamed` line in its example now builds in the generator too.
- "Mixing spellings leaves a parameter unbound" (`:41`) stays true of SysIDE; the generator now refuses it as two inputs on one parameter.

## 4. Membership lists are refused unless they restate the subsetting (Phase 4)

`part :>> servers = (a, b);` is refused (`SI_MULTIPLICITY_UNSUPPORTED` / `elaboration_membership_list_unread`) unless every listed part is already a named member of the collection (`part a : Server :> servers`), each is listed once, and the collection has no unnamed copies left over. That covers the list written in a usage, at package level, as a single value (`part :>> engine = e1;`) and as a dotted override (`:>> rack.servers = (a, b);`). On main the list was ignored: `part :>> servers = (a, b);` with `a` 15 and `b` 20 built two default servers and a total of 20, where the model means 35 (sysml-codegen `evidence/repro/membership/list_only`). The message names the form to write, `part a : Server :> servers { ... }`.

Pinned by cases `membership-list__*` (7) and fixture `membership_list/list_with_subsets` (35, in `tests/execution/test_named_subset_members_teax.py`).

### 4a. New bullet in `docs/patterns/adr002-calculations.md`, "Named members of a collection", the list after "The generator refuses, by name, the shapes it cannot count exactly:" (`:322-328`)

Add: "- a written-out membership list (`part :>> servers = (a, b);`), unless it names exactly the collection's named members, each once, with no unnamed copies left over. Make each part a member by subsetting instead: `part a : Server :> servers { ... }`."

The guide's and skill's rollup paragraph (`MODELING_GUIDE.md.template:130`, `SKILL.md:153`) could gain the clause "a written-out list (`= (a, b)`) is refused; subset instead". Optional.

`docs/syside/examples/unit_evaluation.md` recommends the list form; it is vendored SysIDE documentation and stays as it is (spec).

## 5. Calc usage with its own result expression is refused (Phase 5)

`calc m : Twice { in v = x; v * 3.0 }` is refused (`SI_EXPRESSION_SOURCE_UNSUPPORTED` / `elaboration_calc_usage_result_expression`); on main it generated, dropped the expression and the binding, and failed at run. No agentic-mbse guidance passage mentions this shape (searched `project_templates/MODELING_GUIDE.md.template`, `skills/*/SKILL.md`, `docs/patterns/*.md` for "result expression"), so nothing needs correcting. Optional: one line in the guide's calculation section, "put a calculation's expression in its `calc def`; a usage that writes its own result expression is refused".

## Not checked

- `agents/` and `adapters/` were searched for the dotted and count passages only, with no hits; they were not read for the positional or membership shapes.
- agentic-mbse's own tests were not run against these replacements.
