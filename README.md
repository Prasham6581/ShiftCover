# ShiftCover

A student has a Friday shift from 5 to 8 p.m. Who can cover it? This terminal app checks class and work conflicts, training and a weekly time budget. It shows eligible coworkers first, starting with whoever has the fewest scheduled minutes.

This independent prototype uses one week of fictional data. It has no connection to a university scheduling system. The only languages are Python and SQL. SQLite comes with standard Python on most computers.

Finding cover for shift 1:

```text
ID  Worker      Hours booked   Status
3   Sam         2              Eligible
2   Maya        4              Eligible
4   Ari         0              In class
7   Kai         2              Already working
5   Jules       3              Missing training
6   Noor        4              Over hour budget
```

## Try it on a Mac

Open a terminal and run the following with Python 3.9 or later.

```sh
git clone https://github.com/Prasham6581/ShiftCover.git
cd ShiftCover
python3 app.py
```

1. Enter **1** to look for someone to cover Alex's Friday shift.
2. Try **4**. Ari has a class until 5:30 p.m. and the app rejects the change.
3. Enter **1** again. Pick **3** for Sam. Sam's class ends at exactly 5 p.m. and Sam has fewer booked hours than Maya.
4. Enter **H** to inspect the change history. Press Enter at the shift prompt to exit.

Practice mode starts fresh every time. Use the following commands for the automated tests and for a separate, persistent copy of the fictional week.

```sh
python3 -m unittest -v
python3 app.py --save
```

Saved mode creates week.db beside the program. To start over, quit all copies and rename week.db to a backup. Edits to the sample data in week.sql take effect immediately in practice mode and on the next creation of a saved database.

## Testing simultaneous requests

Open two terminals and run saved mode in each. Start with a fresh week.db. Select shift 1 in both before either person submits. Assign Sam in the first and try Maya in the second. The second change is rejected because the original shift revision is stale. Check history. There should be one successful reassignment.

The app assumes workers are available unless a listed class, shift, skill or time budget rules them out. A worker still has to agree in real life. There is no automatic outreach, authentication or employer integration. Shifts start and end on the same day. The rule for ties is lowest worker ID. Only the first failed rule is displayed.
