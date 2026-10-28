package mvd {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real default 1.0; }
    part def Pack {
        attribute q : Real = 4.0;
        part cells : Cell[3];
        attribute total : Real = sum(cells.capacity);
    }
    part pack : Pack { :>> cells.capacity = q; }
}
