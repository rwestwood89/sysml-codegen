# Evaluate only the selected branch of a numeric conditional

Engineering decision on 2 January 2027. The dc3 U4 example needs a comparison of two scalar inputs. A storage duration defined as zero for zero discharge power also needs the unused division to remain unevaluated. The old evidence reader stopped at the branch wrapper. The new neutral tree contains the comparison and both branch expressions.

## Acceptance

For a scalar calculated result or computed attribute, keep all three operands and every input identity in the authored order. Use an ordinary Python conditional expression so evaluation selects exactly one of its two local expressions. Test both orders, equality, repeated references, a nested conditional and an unselected division by zero. The dependency graph still requires all upstream inputs and calculations. Do not claim lazy execution across modules.

Rebuild from live source and a captured snapshot. Check actual TEAx execution for both routes, including overridden inputs, alongside independent values. Keep refusals for direct calculation bindings, inline constraints, calc-usage results and definitions with no explicit output. Reassess every existing conditional case before revising the refusal records. Review the generated functions for the examples that begin to build.

## Implementation and evidence

The paired reader 5e045ab0 replaces each anonymous branch wrapper with its own expression. The generator consumes ports in condition, true, false order. Python writes the true expression first, so rendering in Python order would connect the wrong inputs. Both renderers share a function whose annotated operands are neutral expression nodes. The ownership manifest checks the annotation for both reads.

The ES-006 fixture now generates a real minimum. Of the 12 cases previously attributed to a missing target, five attribute examples and two named results generate. Two bindings now reach the unsupported binding decision and three predicates stop at the constraint profile. Bare results and local usage results retain their previous refusals. The new negative case pins the unsupported compound predicate to its source line. The refusal recorder measured 220 entries. The missing-target check stays in the mutation suite with a guard for any new example that reaches it.

The [execution test](../../tests/execution/test_conditional_values_teax.py) checks both live and snapshot generation, exercises all six comparisons, and skips a division on a literal false branch as well as at zero power. Both paths and all 208 execution tests passed against the wheel built from 5e045ab0. A separate dc3 experiment compared all 1,734,480 hourly steps for three inverters and three solar input levels against independent conversion arithmetic, including dark hours.

The default regression suite passed 10,390 tests, skipped 11 and excluded the 208 execution tests run separately. The refusal test matrix has fewer rows now that seven cases produce packages. No assertion was removed from the selector ownership tests.
