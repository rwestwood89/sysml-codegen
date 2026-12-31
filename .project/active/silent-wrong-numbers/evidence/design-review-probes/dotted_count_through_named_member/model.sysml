package dcn {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Cell { attribute e : Real default 1.0; }
    part def Pack {
        attribute cell_count : Integer default 2;
        part cells : Cell[cell_count];
        attribute energy : Real = sum(cells.e);
    }
    part def Rack {
        part packs : Pack[2];
        part a : Pack :> packs;
        attribute total : Real = sum(packs.energy);
    }
    part rack : Rack { :>> packs.cell_count = 3; }
}
