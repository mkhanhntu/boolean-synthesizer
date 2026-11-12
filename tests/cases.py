CASES = [
    {
        "name": "first_example",
        "vars": ["A", "B", "C", "D"],
        "minterms": [0, 1, 2, 5, 6, 7, 8, 9, 10, 14],
        "dont_cares": [4, 15],
        "expected_cost": (3, 6),                       # (terms, literals)
        "expected_sops": [{"-00-", "01--", "--10"}],   # B'C' + A'B + CD'
        "expected_epis": {"-00-"},
    },
    {
        "name": "second_example",
        "vars": ["A", "B", "C", "D"],
        "minterms": [0,1,2,5,6,7],
        "dont_cares": [],
        "expected_cost": (3, 6),                                                 # (terms, literals)
        "expected_sops": [{"00--", "-10-", "1-1-"}, {"0-0-", "-01-", "11--"}],   # A'B' + BC' + AC or A'C' + B'C + AB
        "expected_epis": {},                                                     # none
    },
    {
        "name": "third_example",
        "vars": ["A", "B", "C", "D"],
        "minterms": [4,8,10,11,12,15],
        "dont_cares": [9,14],
        "expected_cost": (3, 7),                       # (terms, literals)
        "expected_sops": [{"-100", "1-1-", "10--"},{"-100","1-1-","1--0"}],                   # BC'D' + AC + AB' or BC'D' + AC + AD'
        "expected_epis": {},                     
    },
    {
        "name": "fourth_example",
        "vars": ["A", "B", "C", "D"],
        "minterms": [3,6,7,8,10,11,12,13,15],
        "dont_cares": [],
        "expected_cost": (4,11),                       # greedy algorithm will give 5
        "expected_sops": [{"--11", "011-", "10-0", "110-"}],                   # CD + A'BC+ AB'D' + ABC'
        "expected_epis": {},                  
    },
    {
        "name": "fifth_example",
        "vars": ["A", "B", "C", "D"],
        "minterms": [0,2,3,5,6,7,8,9],
        "dont_cares": [10,11,12,13,14,15],
        "expected_cost": (4,6),                       # (terms, literals)
        "expected_sops": [{"1---", "--1-", "-1-1", "-0-0"}],                   # A + C + BD + B'D'
        "expected_epis": {},
    },
    {
        "name": "sixth_example",
        "vars": ["A", "B", "C", "D"],
        "minterms": [0,2,5,7,8,10,13,15],
        "dont_cares": [],
        "expected_cost": (2,4),                       # (terms, literals)
        "expected_sops": [{"-1-1", "-0-0"}],                   # BD + B'D'
        "expected_epis": {},
    },
    {
        "name": "seventh_example",
        "vars": ["A", "B", "C"],
        "minterms": [3,5,6,7],
        "dont_cares": [],
        "expected_cost": (3,6),                       # (terms, literals)
        "expected_sops": [{"11-", "1-1", "-11"}],                   # AB + AC + BC
        "expected_epis": {},
    },
    { 
        "name": "eighth_example",                   # no mergeable terms, so the only solution is the sum of all minterms
        "vars": ["A", "B", "C", "D"],
        "minterms": [1,2,4,7,8,11,13,14],
        "dont_cares": [],
        "expected_cost": (8,32),                       # (terms, literals)
        "expected_sops": [{"0001", "0010", "0100", "0111", "1000", "1011", "1101", "1110"}],                   # 1
        "expected_epis": {"0001", "0010", "0100", "0111", "1000", "1011", "1101", "1110"},
    },
    {
        "name": "ninth_example",
        "vars": ["A", "B", "C", "D", "E"],
        "minterms": [2,3,5,7,11,13,17,19,23,29,31],
        "dont_cares": [],
        "expected_cost": (6,23),                       # (terms, literals)
        "expected_sops": [{"-0-11", "0-011", "0-101", "0001-", "100-1", "111-1"}],                   # B'DE + A'C'DE + A'CD'E + A'B'C'D + AB'C'E + ABCE
        "expected_epis": {},
    },
    {
        "name": "tenth_example",
        "vars": ["A2", "A1", "A0", "B2", "B1", "B0"], # A > B (3 bits)
        "minterms": [],
        "dont_cares": [],
        "expected_cost": (6,23),                       # (terms, literals)
        "expected_sops": [{"-0-11", "0-011", "0-101", "0001-", "100-1", "111-1"}],                   # B'DE + A'C'DE + A'CD'E + A'B'C'D + AB'C'E + ABCE
        "expected_epis": {"----"},
    }
]