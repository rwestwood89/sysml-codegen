// Audit probe (the design lens's falsifier): a dotted count override in a specializing part def. Model means 3 cells, energy 9.6.
package a8 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part def Car { part pack : Pack; attribute energy : Real = pack.total; }
    part def Car2 :> Car { :>> pack.cell_count = 3; }
    part car : Car2;
}
