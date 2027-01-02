# Evaluate only the selected branch of a numeric conditional

Engineering decision on 2 January 2027. The dc3 U4 example needs a comparison of two scalar inputs. A storage duration defined as zero for zero discharge power also needs the unused division to remain unevaluated. The old evidence reader stopped at the branch wrapper. The new neutral tree contains the comparison and both branch expressions.

## Acceptance

For a scalar calculated result or computed attribute, keep all three operands and every input identity in the authored order. Use an ordinary Python conditional expression so evaluation selects exactly one of its two local expressions. Test both orders, equality, repeated references, a nested conditional and an unselected division by zero. The dependency graph still requires all upstream inputs and calculations. Do not claim lazy execution across modules.

Rebuild from live source and a captured snapshot. Check actual TEAx execution for both routes, including overridden inputs, alongside independent values. Keep refusals for direct calculation bindings, inline constraints, calc-usage results and definitions with no explicit output. Reassess every existing conditional case before revising the refusal records. Review the generated functions for the examples that begin to build.
