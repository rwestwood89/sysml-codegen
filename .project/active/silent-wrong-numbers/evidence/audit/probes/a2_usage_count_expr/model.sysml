// Audit probe: a usage overrides the count with an expression (1 + 2). Model means 3 cells, total 9.6.
package a2 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part pack : Pack { :>> cell_count = 1 + 2; }
}
