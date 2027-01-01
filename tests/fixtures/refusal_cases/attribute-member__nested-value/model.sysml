package Sizes {
    private import ScalarValues::*;
    attribute def Parameter { attribute value : Real; }
    part def Size {
        attribute p : Parameter {
            :>> value = 7.0;
        }
        attribute load : Real = 2.0;
        attribute peak : Real = load * 3.0;
    }
    part site : Size;
}
