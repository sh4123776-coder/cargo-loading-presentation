// x[k][j] is the number of tonnes of cargo j loaded in compartment k.
int numberOfCompartments = ...;
int numberOfCargoes = ...;
range Compartments = 1..numberOfCompartments;
range Cargoes = 1..numberOfCargoes;
range OtherCompartments = 2..numberOfCompartments;

string dataset = ...;
int enforceBalance = ...;
float weightCapacity[Compartments] = ...;
float volumeCapacity[Compartments] = ...;
float available[Cargoes] = ...;
float volumePerTonne[Cargoes] = ...;
float profit[Cargoes] = ...;
float balanceWeight[Compartments] = ...;
float minimumFraction = ...;
float benchmarkTimeLimit = 0; // Seconds of solver wall time, enabled by the benchmark.
int benchmarkLpMethod = 0; // CPLEX's automatic LP method.

dvar float+ x[Compartments][Cargoes];
dexpr float load[k in Compartments] = sum(j in Cargoes) x[k][j];
dexpr float shipped[j in Cargoes] = sum(k in Compartments) x[k][j];

constraint weightLimit[Compartments];
constraint volumeLimit[Compartments];
constraint availability[Cargoes];
constraint minimumShipment[Cargoes];
constraint balance[OtherCompartments];

maximize sum(j in Cargoes) profit[j] * shipped[j];

subject to {
  forall(k in Compartments) weightLimit[k]: load[k] <= weightCapacity[k];
  forall(k in Compartments) volumeLimit[k]:
    sum(j in Cargoes) volumePerTonne[j] * x[k][j] <= volumeCapacity[k];
  forall(j in Cargoes) availability[j]: shipped[j] <= available[j];
  forall(j in Cargoes) minimumShipment[j]: shipped[j] >= minimumFraction * available[j];

  // Each compartment must use the same fraction of its weight capacity.
  forall(k in OtherCompartments : enforceBalance == 1) balance[k]:
    balanceWeight[k] * load[1] - balanceWeight[1] * load[k] == 0;
}

main {
  thisOplModel.generate();
  var timed = thisOplModel.benchmarkTimeLimit > 0;
  cplex.clocktype = timed ? 2 : 1;
  if (timed) {
    cplex.tilim = thisOplModel.benchmarkTimeLimit;
    cplex.lpmethod = thisOplModel.benchmarkLpMethod;
  }
  var wallStart = new Date().getTime();
  var start = cplex.getCplexTime();
  var solved = cplex.solve();
  var cpuSeconds = cplex.getCplexTime() - start;
  var wallSeconds = (new Date().getTime() - wallStart) / 1000;
  var status = cplex.getCplexStatus();
  writeln("CPLEX status code: ", status);
  if (timed) {
    var feasible = cplex.isPrimalFeasible();
    writeln("TIMED,", thisOplModel.dataset, ",", status, ",", wallSeconds, ",",
            feasible ? cplex.getObjValue() : "NA");
    if (feasible) thisOplModel.postProcess();
  } else if (solved && status == 1) {
    writeln("Optimal profit ($): ", cplex.getObjValue());
    writeln("Solver CPU seconds: ", cpuSeconds);
    writeln("Solver wall seconds: ", wallSeconds);
    writeln("SUMMARY,", thisOplModel.dataset, ",", thisOplModel.enforceBalance,
            ",", cplex.getObjValue(), ",", cpuSeconds);
    thisOplModel.postProcess();
  }
}

execute ReportTimedAllocation {
  if (benchmarkTimeLimit > 0)
    for (var k in Compartments)
      for (var j in Cargoes)
        if (x[k][j].solutionValue != 0)
          writeln("LOAD,", k, ",", j, ",", x[k][j].solutionValue);
}

execute ReportSolution {
  if (benchmarkTimeLimit == 0) {
    var variables = new Array();
    for (var k in Compartments)
      for (var j in Cargoes)
        variables[variables.length] = x[k][j];

    var lower = new Array();
    var upper = new Array();
    cplex.getObjSA(lower, upper, variables);
    writeln("Compartment,Cargo,Tonnes,ReducedCost,ProfitCoefficientLower,ProfitCoefficientUpper");
    var i = 0;
    for (var k in Compartments)
      for (var j in Cargoes) {
        writeln(k, ",", j, ",", x[k][j].solutionValue, ",", x[k][j].reducedCost,
                ",", lower[i], ",", upper[i]);
        i++;
      }

    var rows = new Array();
    var names = new Array();
    var rhs = new Array();
    function addRow(name, row, value) {
      var index = rows.length;
      names[index] = name;
      rows[index] = row;
      rhs[index] = value;
    }
    for (var k in Compartments) {
      addRow("weightLimit[" + k + "]", weightLimit[k], weightCapacity[k]);
      addRow("volumeLimit[" + k + "]", volumeLimit[k], volumeCapacity[k]);
    }
    for (var j in Cargoes) {
      addRow("availability[" + j + "]", availability[j], available[j]);
      addRow("minimumShipment[" + j + "]", minimumShipment[j], minimumFraction * available[j]);
    }
    if (enforceBalance == 1)
      for (var k in OtherCompartments)
        addRow("balance[" + k + "]", balance[k], 0);

    var rhsLower = new Array();
    var rhsUpper = new Array();
    cplex.getRHSSA(rhsLower, rhsUpper, rows);
    writeln("Constraint,RHS,ShadowPrice,RHSLower,RHSUpper");
    for (var i = 0; i < rows.length; i++)
      writeln(names[i], ",", rhs[i], ",", rows[i].dual, ",", rhsLower[i], ",", rhsUpper[i]);
  }
}
