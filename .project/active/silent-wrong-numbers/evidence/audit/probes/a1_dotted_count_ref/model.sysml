// Audit probe: a dotted count override whose value is a reference, not a literal. Model means 3 cells, energy 9.6.
package a1 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part def Car { attribute n : Integer = 3; part pack : Pack; attribute energy : Real = pack.total; }
    part car : Car { :>> pack.cell_count = n; }
}
