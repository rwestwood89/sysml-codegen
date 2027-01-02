# Which model values can reach a package?

Keep a generated numerical package usable without silently changing the inputs. The October recommendations are in commit c381fb00 under the subset-profile-conformance work item. Several of those cases changed before this decision.

## RG-1 decisions

| October cases | Treatment and reason |
|---|---|
| 1 and 2, multiplicity | Keep the shipped inheritance and writer precedence fixes. Refusing these models would discard counts the elaborator already resolves. |
| 3, usage with its own result | Keep the shipped refusal. The usage must not silently substitute a definition's result or lose a binding. |
| 4–7 and 9, unsupported calculation expressions | Keep the named manual implementation path. A stub identifies a missing computation and raises until implemented. Declaring a supported result here would supply an unverified value. |
| 8, keyword identifiers | Compile them. Use the same sanitizer on both ends, including when collecting references for ordering. The fixture now computes 2 × 2 + 1. |
| 10, mutually dependent members | Keep a named manual calculation for the entire definition. A coupled calculation can have a deliberate external solve. Do not invent an iteration or a starting value. Cycles between pipeline modules remain blocked. |
| 11, output without an expression | Keep the manual interface. The declared inputs and outputs are useful even when a solver supplies the implementation. |
| 12, parts within items | Keep refusal pending a model of item ownership. Silently omitting a nested part can remove its calculations and costs. Identify a part owned by an item at its declaration, before graph validation. |

Two calculations with equal short names in separate libraries need separate registrations. Use the full module type to share classes. Keep the existing collision check for names that still cannot be distinguished after aliasing.

## RG-2 decisions

Numeric entry points cannot preserve String defaults. Apply the same refusal to unbound String defaults as to bound strings. This includes numeric-looking text because coercion loses its type. Keep concrete descriptive Strings and report each omitted name including aliases. The model retains the value. Templates without instances have no current value on the package boundary.

## General unread-values check

Count every authored write to a live effective feature, including dotted and negative overrides, defaults, input bindings, calculation and usage result expressions, binding connectors, membership and multiplicity bounds. A readable result must name the consuming node or port, a structural decision such as a count, a superseding writer, a manual interface or an explicit omission such as descriptive metadata. An overridden value needs a link to the winning writer. A manual interface cannot account for a missing input. Uninstantiated definitions and deliberately unselected target closures need their own records, since neither is executed. A write with no disposition must block package construction.

The String and keyword cases close specific losses. A general proof still needs the source inventory reconciled against occurrence, writer and port records before sealing. Counting references cannot prove this. A discarded override and its surviving default can have the same consumers.

### First implementation boundary, 31 December 2026

Reconcile live attributes after binding and before returning the instance graph. Enumerate valued declarations from the model's stable element index and attach them to their occurrence scopes. Include targets resolved before the dotted pass mutates nodes. Rank these writes together using the same precedence rule as the count reader. Compare the winning SysIDE element ID against the writer used by the node builder. Require a corresponding graph node with the right typed literal, resolved alias site or computed expression and site. An inconsistency gets SI_INTERNAL_DEFECT with the source and destination name. A model already carrying blocking diagnostics keeps its original explanation.

This catches an ignored write even when an older default remains executable. Six mutations exercise a dropped dotted override, a skipped block, a changed literal, an absent graph node, a missing alias site and a missing expression. This check shares the slot index, precedence rule, dotted target discovery and expression reader with production. It cannot establish correctness of those shared inputs. The next boundary is the set of bound calculation ports and package values, including the reason for deliberate omissions. There is no persisted per-write receipt yet.

### Calculation inputs, 31 December 2026

Re-read effective calculation usages after binding, including the usage's own inputs visible through SysIDE's inputs view. A selected calculation must exist under the expected occurrence. Its effective formals must have matching port names and source metadata. A written value must reach the literal or exact producer it identifies, even when that producer has an identically named sibling in a different occurrence. Unbound definition defaults must retain their modeled value, unit and any unresolved-default classification. Keep existing readiness and model diagnostics ahead of these internal checks.

The port check uses the declaration and occurrence indexes, formal selector, unit reader and path resolver shared with the builder. It detects lost or altered records after selection. It cannot independently prove the selector, the reference resolver or the emitter correct. Redefinition selects the effective calculation as a whole under the existing rule. An unselected calculation's members do not become new bindings on its replacement. The constraint and connector routes and emitted-package accounting still need distinct evidence.

### Explicit binding connectors and behavior, 31 December 2026

A model with a calculation input default of 3, an attribute equal to 42 and an explicit binding between them generated a sealed package whose sole input was 3. The parser reported two connectors in a probe with a second, attribute-level equality. Both were anonymous. Enumerating named features missed both. The KerML BindingConnector query including subtypes also found neither on SysIDE 0.8.4. A separate BindingConnectorAsUsage query found both.

Refuse active explicit bindings with SI_BINDING_CONNECTOR_UNSUPPORTED. Equality does not identify a producer, and it can constrain two otherwise independent values. Do not infer an assignment direction from spelling order. Report the owner and source line. For an uninstantiated part owner, report that the binding is inactive. Ordinary named calculation inputs and attribute aliases remain available. This check runs on fresh source loads and fresh snapshot capture. Earlier snapshots cannot establish whether the original source used connectors.

A scalar pipeline has no action scheduler or state transition semantics. Warn with the authored name and site for action and state definitions and usages and for calculations nested inside them. Separate scalar calculations in the same model can still execute. A warning does not implement an action. Further coverage work includes cardinality on inputs and attributes, effective constraint operands and the emitted values of a sealed package.

### Scalar input and output cardinality, 31 December 2026

A generator probe admitted `in x : Real[8760] ordered` and produced `x: float`. Executing the generated class rejected a list of 8,760 twos and accepted one 2, returning 4 from the doubling expression. In another fixture a collection sum had an explicit manual stub. That refusal at call time still left a scalar signature for the implementer.

Require exactly one value whenever the author declares a multiplicity on an attribute, a calculation or a reference such as its input or return. Admit an omitted bound, literal [1] and literal [1..1]. A symbolic bound might resolve to one, but the generator lacks a proof that it stays one as the inputs change. Refuse the original declaration even in a library. A blank redefinition cannot turn a plural formal in a generated class into a scalar. Check only after earlier binding, index and expression diagnostics have had their turn. Structural copies of parts use the existing occurrence rules. A single element's ordering or uniqueness does not change its value.

This is a boundary for scalar packages. It does not establish support for series. Recreate old snapshots from source to check the original declarations. The stored results for eight formerly admitted cases change, including the unused plural attribute and a scalar argument to a collection formal. The existing unsupported-expression and self-reference explanations take priority for already rejected cases.

### Constraint operands, 1 January 2027

A constraint with predicate `a < b` and default `b = 5` bound `u redefines a` to a left value of 3 and then `:>> a` to a right value of 12. Generation succeeded. The pipeline fed only the right value to the predicate, and the input file contained 12 and 5. Swapping which writer survives can change a pass to a failure. Refuse multiple writes to the same effective constraint formal with SI_BINDING_AMBIGUOUS and identify both names and the formal. Even two apparently equal literals can come from different intended bindings.

For admitted occurrences, re-read the assertion, the profile's effective predicate and its negation. Compare typed constraint ports to the effective formal declarations, local writers and defaults. For inline predicates, resolve each source expression reference in its occurrence. Repeated mentions of the same operand can share one input. Compare both the producer and the complete port inventory. A missing writer, redirected producer or inconsistent occurrence is an internal error. Keep earlier source diagnostics ahead of this audit.

The check shares the profile, declaration index, reference resolver, alias follower and default interpreter with the builder. Its new evidence is the comparison across the binding pass, including when the entire port vanished. It cannot independently prove those shared inputs correct. It does not give executable semantics to excluded assertions or establish what a later projector or package writer does with the operands. Rebuild old snapshots from source.

## Whole ports on 1 January 2027

The first connector check stopped both dc3 builds. The AC facility binds the incoming power port and outgoing heat port to the switchgear and cooler at ac_facility.sysml lines 208 and 209. The DC design does the same at dc_facility.sysml lines 202 and 203. These are structural equalities. Each port carries only an empty item and the scalar calculations already have explicit inputs.

Admit only a pair of whole unvalued ports reached directly or through part usages, with no model features except unvalued items with no model fields. Include inherited and anonymous features. Distinguish them from built-in library members using the loaded model feature IDs. Emit structural_port_binding with the authored location because the graph has no flow solver. An input declared directly with in watts, a value on a transported item, a scalar endpoint under a port or any other unresolved equality still fails. Existing snapshots predate this source check. Rebuild them from the source before relying on the diagnostic.

## Generated defaults and wiring on 1 January 2027

A licensed example on 15d8a598 sealed two inputs, on = 7 and yes = 3. Both JSON values survived. Reading the generated pipeline with the same PyYAML safe reader as simkit produced one input, the Boolean key True with the source for yes. The first wire was gone. Package hashing faithfully covered a file the runtime could not interpret as intended.

Quote ambiguous mapping keys while keeping ordinary package bytes stable. After rendering, check the on-disk input JSON and pipeline against the prepared computation graph before recording the generation manifest. Include null and zero defaults, every group, module, port type and producer, root extraction and each output file. Count names before collapsing any mapping. Missing, duplicate, changed or dangling entries are internal generation defects with a file and field. Actual filesystem errors stay package-write failures. Keep the directory-only re-seal command independent. Its existing manifest checks prevent changing generated files after generation. Fresh generation is required for this evidence. This comparison checks serialization of the selected graph. It cannot validate selection itself, model equations, handwritten behavior or omitted declarations upstream.

## Python schemas on 1 January 2027

The Split example on 18431fc1 returned a successful sealed package. Its input description included `measured at "primary"` and its output description included `net "AC" bus`. Neither the wrapper nor the multi-output schema parsed as Python. Escape the prose in Python string and docstring contexts, including backslashes that would otherwise silently change a path into tabs and line breaks. Leave executable expressions alone.

After checking JSON and YAML, parse the parameter, ordinary wrapper and multi-output schema files from disk and compile them without executing them. Compare class bases, field declarations, types, required arguments, literal defaults, indexed aliases and parameter configuration with the prepared graph. The torus fixtures reuse a calculation with different input orders. Those ports are bound by name, so their order is immaterial. Keep parameter and multi-output declaration order stable. Check the description is a string. The execution example checks its actual content.

A mismatch identifies the file and class and stops generation before the manifest. This guards the writer. It does not verify the source resolver, constraint-specific classes, registry imports or implementation arithmetic. A generated package that predates this change needs regeneration to get the check.

## Registry readback on 1 January 2027

Two calculations can accept identical inputs and have different equations. A pipeline can name both types correctly and still execute the wrong one if the registry exchanges their imports. A test swaps the two class bindings while leaving the complete set of classes, the type names and the pipeline unchanged. The association between each type and its defining class is what catches the swap.

Read and compile the package initializer from disk before writing the manifest. Resolve each local name through its import to the original module path and class. Compare the registered classes, the type overrides and the parameter, constraint and primitive schema list with the prepared graph. Accept different local class aliases. Reject shadowed imports, missing or repeated entries, a changed TEAx factory call or additional statements. This check recognizes the generated syntax and never imports a generated package.

This comparison shares the class owner selection, module path convention and root wrapper table with generation. It guards the final registration step. It cannot establish the correctness of those shared inputs, the bodies of the imported classes, or a consumer's own runtime registry. The existing live and snapshot registry tests separately follow imports to their wrapper inputs. Directory-only verification of old seals remains unchanged.

## Parts declared in items on 1 January 2027

A source model declared a rack in a shipping item and read its capacity. Previously the generator interpreted the rack as a package root and reported missing metadata on the resulting graph. The occurrence builder can expand parts owned by packages or other parts. It has no rule for spelling the price or identity of an occurrence reached through an item. Keep the refusal until that rule exists.

Use the companion agentic-mbse adapter to distinguish item definitions and usages. Report the exact part name, enclosing item and source line when constructing such a root. Leave calculation outputs to their existing checks. A wider ownership test changed the diagnostic for a part returned from a calculation. Comparing all 223 refusal records caught that change. Graph validation still checks root metadata when reading snapshots. No class or occurrence is dropped to make a package build.

## Constraint evidence on 1 January 2027

A pump station has a gate that compares pump capacity with demand. Changing the assertion to its negation left the pipeline and registry intact. A separate change reported a violation as unassessed. The previous writer sealed both packages. All 32 initial mutations got through.

Before writing the manifest, compile the generated evidence files without importing them. Check that predicates and wrappers survived the write. Then compare their syntax with the inputs to rendering. A comparison with the render alone accepts an incorrect template. Use the compiled predicate bodies and the shared three-valued runtime for assembly. Check each assertion against the concrete catalog entry and the graph's input names. Check the forwarded arguments and recorded operands separately. A writer can evaluate the right numbers and still report the wrong ones.

The report takes its input names from the pipeline, its fingerprint from the catalog and its counts from the prepared coverage account. This keeps occurrence names distinct from usage counts. Compare the headline precedence and the output fields too. A model with authored constraints and no assessments still gets a report. The evidence schemas are checked for bases, fields, types, defaults and the coverage validator registration.

The check recognizes the current generated syntax. A change to the wrapper or report template may need a corresponding review here. This verifies assembly of the compiled functions. A defect in the predicate compiler, the coverage calculation or the body of the schema validator still needs its own behavioral tests. This does not revalidate directories sealed by earlier releases. See [mutation tests](../../tests/conformance/test_constraint_values.py).

## Selected outputs on 1 January 2027

The saved MassBudget model sizes a rig and has no executable assessment. On 15e54f19 a complete projection included a zero-input constraint report. Asking for the sizer output dropped the report while retaining the same catalog. Selection had required at least one executable constraint to keep the report. The model already has an independent record of every authored usage. Use that same record for both routes.

Compare the finished calculation, gate and report modules against the resolved instance graph. Follow each typed port to its producer channel or to the parameter with the modeled name, classification, value, type and units. Check repeated references against one public input and distinguish positions of plural operands. Verify the output fields, aliases and execution order. Check the whole graph first. For a selected output, also follow the public wires backwards from the requested modules and every assessment. This checks the typed selection against the actual dependencies and retains the report even when there are no assessments.

The [saved-model tests](../../tests/conformance/test_projected_values.py) include exchanging the feeds of adjacent cells. Both source names still exist in the package and every wire has a valid type. The wrong occurrence is what makes this an error.

This check shares public naming conventions, including constraint identities and the mapping from a requested spelling to its owner. It cannot detect a shared defect there. It checks attached ports. It cannot account for an unused declaration that never reached a port, verify the arithmetic in an implementation or recover a missing report from an old package. Regenerate selected packages from the same snapshot to include the report.

## Generated equations on 1 January 2027

Changing the panel area implementation from multiplication to addition used to produce a sealed package. Exchanging the two fields of a returned tuple could also pass. The registry still imported the right class and all the upstream wires were intact.

Read each generated wrapper from disk and compare its argument forwarding, validation, implementation import, call and returned fields against the projected module. A shared class can receive the same named arguments in different orders at different occurrences. Its own positional call must agree with its own signature. A tuple of results must arrive in schema order.

Check each newly written implementation against the compiler's ordered steps, outputs and scalar helper. A newly written manual stub must still raise the missing implementation error. Preserving an existing implementation leaves the owner responsible for its body. If several occurrences share one file, a later decision to preserve a class already written in this run does not exempt it from checking.

The [tests](../../tests/conformance/test_generated_equations.py) alter files after rendering and also change the writer's output directly. None of these checks executes generated code or proves the expression compiler, shared scalar helper or manually retained body correct. A directory re-seal cannot reconstruct the compiler inputs. Run fresh generation for these checks.

## Live attribute writers on 1 January 2027

A three-cell pack and a spare pack both start at 2 W per cell. A single override writes 5 W to every cell of the first pack. The earlier check detected a wrong value at a recorded target. It accepted three injected errors in the list of targets itself. Omitting the entire override, omitting one cell or exchanging one of the targets with a cell of the spare pack all left plausible values.

Before trusting that list, reconstruct its expected members from the anonymous source declarations, the owner occurrences, containment addresses and slots. Match each source, owner and target exactly once. Enumerate the owner scopes before looking at the graph nodes so that a missing graph node cannot shorten the expected list. Keep the existing check of the winner and its expression on top of this. The [target tests](../../tests/conformance/test_writer_audit.py) include an extra duplicate that used to fail later as a conflict.

Run `uv run sysml-codegen attribute-writes --models tests/fixtures/default_count/c_dotted_count` to inspect the result. The count declared on line 6 has a superseding write on line 11. The effective value is 3 and sets the array count. Each of the three capacity values has a separate reader edge to the calculation of total capacity. Its result feeds the energy alias.

The report covers the named attribute slots of packages and parts, their overrides and inactive writes from part owners with no occurrences. It keeps the exact ID for every resolved target and identifies anonymous writers by source location, owner and path. The writer's session-local UUID stays out of the JSON. A strict live elaboration has to succeed before anything is published.

The original report stops at the instance graph. A value with no direct reader can be a result, documentation, a count or an unused input. A reference to an alias tells us which alias reads the value. It cannot by itself tell us whether that alias will be used in a selected package. Calculation formals, membership lists and inactive definitions of other kinds need their own records. The address resolver, source classification and occurrence indexes are still shared. A defective shared selector may affect both checks. A v6 snapshot cannot reconstruct losing writers.


## Trace a selection

Use `attribute-writes --models PATH --project` to see the full projection. Use one or more `--target OUTPUT` options to see the same population marked by selection. A channel or an unambiguous module and field identifies the calculation. The generator keeps all outputs of each included calculation and the dependencies of admitted checks. An unknown output or an inconsistent projection produces no document.

The [projection check](../../src/sysml_codegen/elaboration/projected_values.py) collects the exact identities of confirmed module owners, parameter sources and output ports as it verifies the completed graph. This keeps the [report](../../src/sysml_codegen/elaboration/attribute_writes.py) independent of the mutable indexes used to construct those wires. The [tests](../../tests/conformance/test_attribute_writes.py) clear those indexes, drop parameters from a selection, and cover an input alias, a result alias, a count, a library default, a bound literal and an independent constraint.

Read the `projection` field on each effective write alongside `sets_count`. A parameter with `selected: false` reaches the full projection and is absent from the requested one. A `no_parameter` write has no public input even in the full graph. Counts can still affect elaboration. An input alias records the resolved target and its selection status. The graph has already followed the alias, so those fields cannot prove which spelling a consumer used. An output alias records the canonical channel. Superseded and inactive writers retain their original dispositions. The synthetic report aggregator has no source node.

A trial with dc3 at 83ebce8 selected `ac_offers__co2_high__capital_cost__capital_cost` from the storage contract. It used three of 121 parameters and one of 66 calculations. Selecting the engineering cost difference in the full dc3 model retained 271 of 280 modules including required checks. In both cases the complete and selected reports retained all the original writer records. The hourly and mixed step examples also retained their records.

The module inputs describe the projected source and default of each port, including unresolved defaults. A null default alone does not establish that an author supplied a value. This report cannot recover every source assignment to a formal, prove the arithmetic in an implementation or determine whether an unconsumed attribute ought to drive a calculation. Keep those questions separate from the checked wiring.

## Calculation input sources

On 1 January 2027 a test substituted the base calculation for its local replacement. Both were valid divisions. The base used a shared input of 9 and a default divisor of 3. The replacement should have used the original numerator default of 6 and a written divisor of 4. Checking the ports of whichever calculation was present allowed the substitution to pass.

Group all attached calculations by occurrence and feature slot. Apply writer precedence to the attached declarations again and check that each one reaches the winning node and definition. Then reconcile that node's own inputs. A redefined calculation replaces the earlier calculation as a whole. An input on the old usage does not automatically bind the new one. Also check the exact type of a modeled default, since Python equality alone accepts an integer in place of the same floating-point value.

Use `attribute-writes --models PATH --calculation-inputs` for the source locations. The [tests](../../tests/conformance/test_calculation_writes.py) exercise a renamed binding, a superseded input, an inactive part owner, an unresolved expression and output selection. This is an optional live report. The occurrence and winner checks apply even without requesting it. A superseded row points to the replacement usage without assuming that it even has the same inputs. The winning rows carry the formal, whether it declares a default, and the confirmed parameter or producer connection. Selection describes the module. A superseded value stays superseded even when the replacement module is selected.

The report covers explicit calculation usages. Computed attributes are still in the attribute table. On dc3 revision bdda0e8 the full model has 380 bound usage inputs. The hourly and mixed step examples have 11 and 28. The storage catalogue has 187 attribute records and no usage inputs. Its calculated attributes do not require explicit calculation usages.

The occurrence and feature indexes and precedence function remain shared with construction. This check cannot detect a mistake common to both paths. It does not enumerate all defaults on unused calculation definitions or recover inactive writers from a snapshot. A blank redefinition of an input with a default also needs care. In a separate probe the definition had a numeric default of 6.0, the native evaluation with the blank input failed to evaluate the output, and projection rejected the extracted text '6.0'. Keep that refusal. Omitting the input and writing a blank redefinition gave different native results.

## Membership lists

A rack has two servers. The model lists their names and also declares them as subsets of the collection. On 1 January 2027 a test added a third operand, 3.0. Generation still sealed the two-server package, with the unchanged power inputs of 15 and 20. Reference inspection found both servers correctly. Counting references could not detect the extra literal, a null operand or arithmetic around one server.

The [expression inventory](../../src/sysml_codegen/elaboration/expression_evidence.py) now records the number of operands only for a single plain reference or a flat comma expression of plain references. Agentic still reads the operands and resolves each reference. The [elaborator](../../src/sysml_codegen/elaboration/elaborate.py) checks the number against both the exact uses and the occurrences. The original checks on bare names, owning scope, subsetting and uniqueness still apply. Malformed values name the original expression in the diagnostic. A valid restatement leaves the subsetting rule in charge of the actual occurrences.

Run `uv run sysml-codegen membership-lists --models tests/fixtures/membership_list/list_with_subsets` for a [tested example](../../tests/conformance/test_membership_values.py). The two reported names have different occurrence IDs. For an inherited list each parent has a separate record. A replaced list points to the effective declaration. A part with no instances has no occurrence addresses. The report keeps the ordering of the written references so a reader can find each one. It does not set the order of generated members. As with the other source reports, run it on the live model. The package and the snapshot cannot recover a discarded operand.

The membership check shares the occurrence and slot indexes with generation. It cannot establish whether the indexes themselves faithfully represent every source declaration. Ordered collection execution, inactive definition defaults and values outside the validated subset still need separate treatment.

## Defaults on calculation definitions

On 1 January 2027 a generated package accepted an Integer input with a default of 9,007,199,254,740,993. SysIDE and the serialized expression both retained every digit. The default resolver converted the value to a float, dropping one. The parameter JSON, Python schema and contract all contained the same rounded number. An implementation subtracting 9,007,199,254,740,992 from that input would give zero instead of one. Comparing the three artifacts with each other could never detect the change.

Keep the integer until the entry point can be checked. Refuse a value that changes when converted to the numeric input format. Test exact equality against the original integer, since 9,007,199,254,740,994 still fits. The [regressions](../../tests/integration/test_integer_inputs.py) cover a definition default, a signed default, an attribute and a usage literal. Refusal names the input and the original value. Run from source again for older snapshots. A snapshot containing a rounded default cannot recover the lost digit. This check covers the input conversion. Arithmetic within a calculation may still round.

Use `attribute-writes --models PATH --definition-defaults` to see a declaration even if no occurrence uses it. The report enumerates the locally authored inputs of each calculation definition via the member and input views and matches their exact declaration IDs to selected formals. A declaration with no effective port has an empty list. An active default can have both projected and overridden occurrences. A blank usage input has a separate status if projection accepts it. An unresolved expression still requires an input. Selection flags apply to the individual ports. An unselected use remains in the inventory. This is a check on the projected wiring. It cannot tell whether a later scenario supplies a different number or whether the implementation uses its argument.

The [tests](../../tests/conformance/test_definition_defaults.py) use two declarations with identical names and values under different owners, an idle calculation, a partial selection, a default expression needing a manual value and an override of an inexact default. The report shows direct numeric or Boolean literals. For other expressions it gives the expression kind and location. At dc3 revision adfb71d there were **zero** authored calculation input defaults in each of the full model, hourly step, mixed step and storage catalogue. Their live usage reports have 380, 11, 28 and zero input records respectively. The models supply the inputs at the usages or use computed attributes.

This inventory covers input values owned by calculation definitions. It does not count every constraint, intermediate or output expression. A default replaced by a more specific declaration may have no effective ports even when its owning type has instances. A missing port alone is insufficient to conclude a library is unused.

## Constraint inputs

Run `sysml-codegen constraint-inputs --models PATH` from live source. Add `--target OUTPUT` to mark the modules selected with that output. A calculation can be outside this selection even while all checks stay selected. Three lists in `constraint-inputs/1` answer different questions.

* `usages` gives a source line, disposition and reason, any inapplicability annotation, and the occurrences and assessed modules for each authored usage. A non-reaching usage can have local `inactive_inputs` even though its owner has no instances. These do not count as effective ports.
* `inputs` links each effective operand to its source, usage, formal and projected parameter or producer channel. Use the occurrence node to join this list to the first. A repeated inline operand appears once per reference, even if both read the same port. For definition-typed checks, a usage can rename the input. The binding names the projected port, while the formal names the original declaration.
* `definition_defaults` includes declarations on unused constraint definitions. Each records its uses by exact declaration ID. For example, a default of 5.0 and a local binding of 4.0 appear as an overridden default and an effective binding. A blank local input leaves a null parameter even if the definition says 5.0. It has status `blank`. A default that needs a value supplied at execution is `unresolved`. A declaration with no effective uses has an empty list.

With dc3 adfb71d the full model has 216 eligible definition-typed usages, 216 occurrences and 344 local bindings. The hourly step, mixed step and storage catalogue have no constraint usages. All four have zero defaults on constraint definitions. These counts describe source and wiring. They say nothing about whether a particular input passes a check.

A mutation swapping the formal identities of two projected constraint inputs left the parameter sources alone. Package generation already refused it at a later check, while live inspection returned the three modules. The shared projection check now compares both names with the provenance for the exact formal. The elaborator also compares the complete usage records before and after binding, since dropping a non-reaching usage leaves no dangling occurrence. The [tests](../../tests/conformance/test_constraint_reports.py) cover these mutations, local overrides, blank inputs, unused definitions, repeated inline operands and target selection.

## Calculation local names

A [live example](../../tests/fixtures/refusal_cases/calc-def-local__shadowed_input/model.sysml) sets `load_high` to 5, doubles it in `'load-high'` and adds one to the doubled value. At 5cca9df9, live generation accepted and sealed this implementation.

```python
load_high = inputs.load_high * 2.0
return inputs.load_high + 1.0
```

Calling the generated function returned 6.0. The specified result is 11.0. The compiler tracked both declarations by UUID, then the expression renderer classified the normalized reference as an input. The implementation check agreed with the already incorrect compiled expression.

Reject duplicate Python names among the assignments used by a calculation. Also reject assignments whose names match an input field or the generated function parameter `inputs`. The refusal reports the definition, Python name and declaration identities. This keeps the existing renderer and public field names stable. Separate definitions can still use the same names. An unused local is never assigned, so it cannot shadow another value.

A second [test](../../tests/conformance/test_calculation_locals.py) found that a member could reference itself. Ignoring that dependency allowed the generated implementation to read a local before assigning it. A direct self-reference now enters the dependency graph and receives the same manual implementation verdict as other cycles.

Both checks operate on live calculation definitions. Rebuild older snapshots from source to apply them. The full dc3 projection with these checks accepted 420 attribute writes and 280 modules. This check does not establish that every authored intermediate contributes to a result or validate retained owner code.

## Calculation members

A connected input can be absent from every output equation. Run `attribute-writes --models PATH --calculation-members` to check this separately from the binding check. The report keeps all previous default and projection information. It adds a list of definitions with compiler plans and occurrences. A definition with no occurrences has an empty `uses` list. A target selection keeps every entry and marks the occurrences included in that projection.

For each declared calculation member the [report](../../src/sysml_codegen/elaboration/calculation_members.py) gives the source, declaration ID, Python name, direction or intermediate role, whether a value was supplied and the modeled declaration IDs referenced by its expression. Starting from every declared output, follow references backwards to each input. Stop at the input because the definition default can be overridden at a usage. Use `definition_defaults` and `calculation_inputs` to see which value supplies the port. `reaches_output` records that structural dependency. It cannot tell whether a change would cancel algebraically or which branches a given input activates.

The intermediate assignment number and return position count from one in the compiler plan. An output read by another output can have both. They are empty for a body requiring manual code. The report retains reference cycles and the compiler's reasons in that case. A planned step needs a selected occurrence before it contributes to a generated module. The report makes no claim about the behavior of a handwritten replacement.

A live input row links to its formal by `formal_id`. For a formal outside the output dependency graph, `same_source_checks` lists every projected constraint port bound to that same parameter or producer channel. An empty list means no direct constraint binding was found. Other modules can still consume the source. A matching numeric value or a shared port name cannot establish source identity. The [tests](../../tests/conformance/test_calculation_members.py) include two equal values with different consumers and two declarations that share a Python spelling.

On dc3 at 556acda the annual model has 20 definitions and 63 calculation occurrences. Three of 160 input declarations do not feed any of the 94 outputs. Each occurs twice. Network and storage demand at average and peak are limited to zero at the facility boundary. The generator minimum loading fraction feeds the domain and loading checks. All six usage bindings share their source with a constraint. Reporting this distinction avoids refusing those legitimate designs. In the mixed hourly controller, all 28 inputs and 38 intermediates feed outputs. In the smaller hourly model all 11 inputs and eight intermediates feed outputs. The storage catalogue has no calculation definitions.

This closes the inspection gap for extracted calculation bodies. It does not prove that extraction captured every authored form. Keep the general unread-values check open.

## Check the authored calculation before compilation

The member report starts with extracted names. Three real SysIDE inputs exposed a gap before that point. A typed local reference with no direction was absent. An `inout` member became an input alone. A second assignment to an already valued output vanished while the first value still compiled. For example, `out y : Real = x; y = x + 1.0;` produced a fully compilable report for the first expression, despite a shadowing warning.

The [source check](../../src/sysml_codegen/extraction/calculation_inventory.py) runs after the live declaration identity checks and before compilation. It scans direct features by owning calculation independently of the extractor's member filter. It checks declaration identities, normalized names, input and output roles, and the exact expression object IDs attached to results and intermediate values. Expression IDs are compared within a single load only. A mismatch reports an internal defect. Seven [mutation tests](../../tests/conformance/test_calculation_inventory.py) remove a definition, a port, an unused value or an expression, replace a result expression or change a name.

Admit a named scalar reference local with a value just like a typed attribute local. It can feed another expression or remain visible as unused. Reject a two-way port because the package cannot preserve both directions. Refuse an assignment that collides with an already valued result. Give the member name and location. Keep the established manual implementation path for a single assignment after a result with no inline expression. The compiler still has no expression for that result and cannot produce an automatic implementation.

The source check covers direct scalar calculation members at live elaboration. It relies on the loaded model's feature and owner views. It does not prove that parsing preserved all text, check inherited bodies, prove handwritten implementations, or reprocess sealed snapshots. Input defaults and occurrence bindings have separate checks. The broader unread-values item remains open.

## Explicit calculation specialization

On 1 January the parent calculation in the [regression test](../../tests/conformance/test_calculation_inventory.py) declares an input, a local and two outputs named cost and tax. The child redeclares one input and one output. The SysIDE parameter sequence for the child is x, y, tax and the library result. Only x and y appeared in the extracted child. Compilation reported success without tax. Another case referencing the parent's fee failed later as a dangling edge.

Reject an explicit specialization on a calculation definition during the live inventory check. Report the child location and the parent. Generating only owned ports loses obligations. Appending the parent's ports would duplicate the ones redefined by position. To support this shape we need effective parameter identity, replacement of inherited defaults and local references in the child's context. The automatic library base remains supported. A part that inherits a calculation usage remains subject to the existing occurrence rules.

Rebuild old snapshots from source. The member check cannot recover an inheritance edge omitted from serialized evidence.

## Reconcile feature values

On 1 January 2027 the first comparison of the parser's feature values with generator records found 56 unexplained assignments under one unused part definition in the fusion-tea library. Each of 14 structured economic parameters carries a value, two bounds and a sensitivity. Each loaded design carried these declarations even without building the part. An unused part gives them no target.

The [small active example](../../tests/fixtures/refusal_cases/attribute-member__nested-value/model.sysml) exposed a separate problem. A part gives the nested member a value of 7. The generator could finish without preserving that value. Referring to that member from another expression already stopped elaboration. A standalone assignment needs the same protection. Refuse a value inside a structured attribute on an active part or package. Follow a local redefinition back to the attribute using the feature slot, since SysIDE represents the local declaration as a reference usage. Keep the nested write on an uninstantiated part as inactive. Supporting it would require a slot and a writer decision for each nested member.

Use `source-values --models PATH` for the [independent comparison](../../src/sysml_codegen/elaboration/source_values.py). It reads the FeatureValue relationships and the value expressions visible on Features in one live model. The join uses parser identity within that load. Dotted features do not require stable UUIDs across runs. The report publishes the path and source location, with the target occurrence where available.

* A feature must have one value relationship and the visible expression must agree with it. Otherwise its status is `inconsistent`.
* Anonymous argument features of invocations count as operands. A named value, a usage or an anonymous dotted override stays in the comparison.
* An assignment can have several records. One default can supply one part and be superseded in another. The declaration alone counts even with no instances. Calculation outputs and intermediate assignments carry the compilation status. For dependencies from the outputs, use the calculation member report.
* An action or state the live generator warned about can account for an omitted value. The omission is explicit. Effective descriptive strings carry a metadata flag using the same alias walk as the build. No string contents are included.
* An assignment with no explanation is `unaccounted`. Any such value or parser disagreement makes this command exit 1 after writing its report. A rejected model supplies no report.

The dc3 comparison found 3,101 relationships. Of these, 1,863 represent invocation operands. The other 1,238 assignments comprise 420 attribute writes, 380 calculation bindings, 344 constraint bindings and 94 calculation outputs. The eleven fusion-tea designs were checked with the library and their required design imports. Each included the 56 inactive writes above.

The assignment table covers live feature values. A recorded value can be unused, overridden, metadata or part of a manual calculation. Results written without a FeatureValue have a separate table. This check cannot prove that the parser captured all source text, or that a handwritten solver uses every input. The general check is still open. Rebuild existing snapshots from source to apply the new nested assignment refusal.

## Reconcile result expressions

A constraint can end with `a + c < b`. The parser attaches this expression to the constraint using a ResultExpressionMembership. Counting FeatureValue relationships alone cannot account for the comparison.

The [live result report](../../src/sysml_codegen/elaboration/source_results.py) adds a `results` object to the [source report](../../src/sysml_codegen/elaboration/source_values.py). The original assignment counters keep their earlier meaning. The command reads the owning memberships and the results visible on calculation and constraint owners. A single relationship must agree with the visible expression by parser identity. The output gives the owner name, kind and location. It keeps session-local identities out of the public record.

For each eligible usage, the report identifies the declaration that supplies its predicate. An inline constraint supplies its own expression. A typed assertion uses the constraint definition identified by its typing relationship. Each admitted node must point to the right declaration, have the expected scope and contain the expression extracted from that source. The number of occurrences must match the usage record. The command returns failure for an unexplained result, inconsistent parser views, a missing source or a changed predicate. A model rejected before elaboration supplies no report.

The [example with two stores](../../tests/conformance/test_source_values.py) has three result expressions. Two instances each use the shared bound and the inline comparison. The third expression is an unused constraint definition. It has an empty list of checks. The tests remove an occurrence, change a predicate, drop one relationship and hide a declaration separately. Each mutation makes the command exit 1.

The [extractor](../../src/sysml_codegen/extraction/extractor.py) still refuses calculations with no output channel. Eight of the 227 stored refusals had trailing expressions. They formerly suggested adding a missing result, even for an author who had written `return r : Real; a - b`. The diagnostic now directs the author to assign the expression to the named output. The refusal code and reason are unchanged.

The check applies to one live load. It reuses the expression extractor and cannot catch a defect shared by both readings of an expression. It does not certify the semantics of a handwritten calculation or recover omitted declarations from a sealed snapshot.

On 1 January 2027 the live comparison at `1acbf393` found 14 result relationships in dc3 and matched 216 checks. Each of eleven fusion-tea design loads included the same 42 source relationships from the shared library. Together the loads matched 352 checks, including two designs with no active checks. Each report had zero inconsistent, missing or unaccounted results. Two complete scans produced identical JSON files for each input set. The expression ownership test includes the new reader in its inventory of modules that use the SysIDE adapter.

The default generator suite passed 10,413 tests and skipped eleven. It used editable checkouts of this generator and agentic-mbse 4006077a, without TEAx on the import path. The separate execution suite passed all 200 tests with the generator source at 1acbf393, agentic-mbse 4006077a and TEAx 1989b68. An earlier test environment lacked the CLI entry point and the companion source tree. The full run also exposed the new raw parser reader missing from the ownership inventory. That test now checks its inclusion.

Scanning the eight dc3 study packages separately found five unaccounted assignments. They supply feedback names in metadata annotations on the hourly and mixed step inputs. The dc3 controller reads them separately from generated arithmetic. This is an outstanding gap for making the comparison mandatory.

## Apply the comparison before accepting a graph

Live elaboration at dd13a1d4 now runs the [feature](../../src/sysml_codegen/elaboration/source_values.py) and [predicate](../../src/sysml_codegen/elaboration/source_results.py) comparisons on the graph that will be used for generation. It collects the attribute, calculation input, default, calculation member, constraint and membership records in that same load. An unexplained or inconsistent row, a missing constraint declaration or an unmatched predicate stops the [live route](../../src/sysml_codegen/orchestration/elaborated_pipeline.py) with `SI_EVIDENCE_INCOMPLETE` and reason `source_value_unaccounted`. This also protects new snapshots. Replaying an existing snapshot cannot reconstruct the original parser views.

The [anonymous attribute case](../../tests/fixtures/refusal_cases/anonymous-declaration__attribute_usage/model.sysml) used to generate a package while dropping the value assigned on line 5. It now names the owning part and line. Give the feature its own name to carry it into the scalar graph. The refusal matrix records that one change. Neutralizing the new check restores the old outcome for this witness. The [live tests](../../tests/conformance/test_live_value_check.py) also remove an otherwise valid dotted assignment, a predicate and its declaration, and verify that a failed capture leaves a preexisting file in place.

Only the inspection command `source-values` can still return the comparison that caused this refusal. An earlier failure produces no comparison. Callers requesting a partial graph to inspect existing diagnostics keep those diagnostics. A clean graph still runs the comparison even in non-strict mode.

The two dc3 hourly controllers set feedback metadata on ports. The report identifies each direct redefinition of a declared metadata field by field and annotated owner, without emitting the payload. Named data members of item, requirement and attribute definitions outside the scalar projection are shown as omitted. A separate assignment matching the unvalued output of a calculation that requires manual implementation is also shown as omitted. Neither is credited as a generated computation.

This check can detect an entirely missing writer. Multiple occurrences can share one writer, so the presence of one record alone does not establish that all expected attribute occurrences were projected. Predicate counts have a separate occurrence check. An earlier parser omission shared by both source views, an incorrect extraction shared by both predicate readings, and the behavior of retained or manual code remain outside the claim.

At dd13a1d4 the ordinary generator suite passed 10,441 tests with 11 skips. All 200 execution tests passed separately against that source archive. All 228 refusal records matched, including the new witness. The full run still reports the existing pytest deprecation for an iterator in test_constraint_name_safety.py.

## Check each effective attribute occurrence

A three-cell battery can have one authored capacity and three values to project. Removing the record for one cell still left the other two records on that declaration. Before b8e6e254 the comparison accepted that altered report.

The [target check](../../src/sysml_codegen/elaboration/source_values.py) starts with the graph of valued attributes, including aliases, and calculations synthesized from attributes. Each target needs exactly one effective writer. That writer must identify a feature with a value in the source load and agree with its selected writer. The earlier source-to-graph audit still checks precedence, literal value, alias and expression identity. A superseded assignment explains a declaration but does not add an effective writer. Blank inputs do not require one.

The `targets` section of `source-values/1` reports expected and effective counts plus the affected occurrences. The [new tests](../../tests/conformance/test_writer_targets.py) cover missing and duplicated records, a wrong destination with the right total count, a missing graph node, a different winner, an unknown source and loss of computed and alias assignments. A discrepancy fails the CLI, generation and new snapshot capture. If the same failure also removes the last record for a declaration, the live refusal prefers the source location. The report preserves both findings.

In the live comparison on 1 January 2027, the main dc3 model had 420 targets. The annual contract, hourly mix, hourly step, staged hourly study, mixed step, plant capital, staged service study and storage contract contributed 18, 15, 8, 443, 28, 26, 337 and 187 respectively. All matched. Eleven fusion-tea loads contributed 8,006 targets, counting shared libraries separately. Integrated ARIES-CS includes its transfer design, HIF includes generic IFE, and Stellarator 09 includes generic MFE. The two generic loads had zero valued attribute occurrences. All eleven matched. Those counts say nothing about the implementation of manual calculations.

The graph supplies the target set for this reverse comparison. If a common upstream error hides an occurrence from every source and graph view, this check cannot recover it. Distinct superseded assignments and calculation input bindings still rely on the separate source inventories.

At b8e6e254 the ordinary suite passed 10,450 tests with 11 skips and one preexisting pytest iterator warning. All 200 execution tests passed separately on the source archive with TEAx 7868837 and agentic-mbse 4006077a.

## Check each calculation and constraint input

One assignment can bind a calculation in multiple copies of a plant. The old comparison still saw that assignment after one copy lost its binding record. All 15 initial mutations in the [occurrence tests](../../tests/conformance/test_input_targets.py) exited successfully before this change. One removed both a graph port and its record. Counting the remaining records against graph ports would miss that case.

The [input comparison](../../src/sysml_codegen/elaboration/source_inputs.py) checks the active inputs of each ordinary calculation against the formal declarations from the extracted body. It also matches inputs to the graph. A calculation port uses the local declaration where one exists. A typed constraint uses the formal declaration even when the author renames a binding. A blank override, an absent required parameter and an inherited default are separate cases. The check uses the source assignments to tell them apart. Synthesized attribute expressions have their own checks. Superseded and inactive declarations have no active ports.

The new `ports` section of `source-values/1` counts distinct recorded ports. An inline comparison that reads x twice still has one port for x. Individual reads are checked during expression binding. A discrepancy fails the command, live generation and new snapshots. Existing snapshots cannot supply this evidence. The extra check against the calculation body does not extend to the signature of a typed constraint. If a common upstream omission removes an input from every view, this comparison cannot recover it.

At fb89a718 the default suite passed 10,468 tests with 11 skips and the existing pytest iterator warning. All 200 execution tests passed separately with TEAx 7868837 and agentic-mbse 4006077a. Across the main dc3 load and eight study loads, the comparison matched 724 and 1,038 active ports respectively. Two partial study directories initially lacked their prerequisite libraries. Using the hourly and service builders to stage the complete models resolved those parser errors. Eleven fusion-tea design loads matched an additional 6,468 ports, counting shared dependencies on each load. Removing the new section left each of the 20 reports equal to its earlier attribute check result.

## Arithmetic on a named return

The dc3 case U7 and the stored ES-011 model both reproduced a missing declaration when a downstream expression multiplied a named return. The producer was present. SysIDE records an implicit redefinition from each named return to the generic library result `Performances::Evaluation::result`. Following that redefinition for type lookup discarded the local scalar typing.

Read the local declaration only when its exact identity has an output producer and its owning relationship is a return parameter membership. Use the existing requirement for one supported scalar type. Keep ordinary slot lookup for other features. An absent declaration still stops generation. The old case no longer witnesses that refusal, so the inventory records the gap and a test removes the declaration from the index directly.

[Two calculation usages](../../tests/integration/test_return_expressions.py) share one definition. At supplies of 8 and 12 their output differences are 4 and 6. Multiplying the second output by supply yields 16 and 36. The [execution test](../../tests/execution/test_return_expressions_teax.py) checks both usages and both downstream channels on live and snapshot generation. This change concerns generator support. Project rules on where to place arithmetic continue to apply.

Verification at f3aaba98 with agentic-mbse 1d415122 and TEAx 7868837 passed 10,458 generator tests and all 202 execution cases. Eleven generator tests skipped. The existing pytest iterable warning remains. The return case changed from refusal to generation, so the refusal-specific parameter counts changed too. The ten reference-document checks passed after updating the explanation.

## A constraint checks the calculation input it names

In dc3 U5, a part owns a calculation and a typed constraint. The constraint binds to an input on that calculation. Looking up the input as if the calculation were a part lost the connection. The generator now uses the calculation usage and the bound member identities in the same scope to find the source already serving that port. The constraint receives the same attribute or output. Each call and each part copy gets its own lookup.

This rule requires a direct two-member path, a matching effective calculation usage and a resolved upstream source. It leaves unbound inputs and usage literals out because exposing a second independent value could let a guard pass on another number. It does not extend to other consumers, more distant parts or inline predicates. Calculation input order and formal selection still apply first.

[Integration tests](../../tests/integration/test_constraint_calculation_input.py) cover the ES-002 local case and wrong connections across two calls or two copies, replacing an input with a literal, and redirecting both a calculation and a guard. The [TEAx checks](../../tests/execution/test_constraint_calculation_input_teax.py) cover all four verdicts with three sets of inputs, reading an attribute or a calculation output, on both the live and snapshot paths.

Revision f2803858 passed 312 focused checks, 10,454 generator tests and all 206 real execution cases with agentic-mbse 1d415122 and TEAx 7868837. Eleven cases skipped and the existing pytest iterable warning remains. The refusal-specific test count changed when the stored local constraint case became a generating case. The other ES-002 cases still exercise their recorded outcomes.
