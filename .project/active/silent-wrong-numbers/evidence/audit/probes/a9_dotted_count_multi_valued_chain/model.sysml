// Audit probe: a dotted count override through a multi-valued part (two packs). Model means 3 cells per pack, fleet total 19.2.
package a9 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part def Fleet { part packs : Pack[2]; attribute total : Real = sum(packs.total); }
    part fleet : Fleet { :>> packs.cell_count = 3; }
}
