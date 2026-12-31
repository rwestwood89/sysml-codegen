package mp {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part servers : Server[2] = (a, b);
    part a : Server { :>> power = 15.0; }
    part b : Server { :>> power = 20.0; }
    attribute total : Real = sum(servers.power);
}
