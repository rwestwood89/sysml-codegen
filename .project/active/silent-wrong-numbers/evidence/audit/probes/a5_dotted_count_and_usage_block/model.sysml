// Audit probe: a dotted count override in car and a block override of the same count inside car's pack. Expected: refused (two override writers), never 2 cells.
package a5 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part def Car { part pack : Pack; attribute energy : Real = pack.total; }
    part car : Car {
        :>> pack.cell_count = 3;
        part :>> pack { :>> cell_count = 4; }
    }
}
