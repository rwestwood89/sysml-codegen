package tu {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part pack_a : Pack { :>> cell_count = 3; }
    part pack_b : Pack;
}
