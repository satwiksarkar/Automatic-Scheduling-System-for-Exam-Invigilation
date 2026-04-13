from ortools.sat.python import cp_model

def test():
    model = cp_model.CpModel()
    x = model.NewBoolVar('x')
    y = model.NewBoolVar('y')
    model.Add(x + y == 1)
    
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    print(status == cp_model.OPTIMAL)

if __name__ == "__main__":
    test()
