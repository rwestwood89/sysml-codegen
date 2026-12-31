package cw2 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute capacity : Real = 3.2; }
    part def Pack {
        attribute cell_count : Integer default := 2;
        part cells : Cell[cell_count];
        attribute total : Real = sum(cells.capacity);
    }
    part def Car { part pack : Pack; }
    part def Garage { part car : Car { :>> pack.cell_count = 3; } }
    part g : Garage { :>> car.pack.cell_count = 4; }
}
