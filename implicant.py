class Implicant:
    def __init__(self, pattern, minterms):
        """ Initialize an Implicant from a pattern such as '01-0' and the minterms it covers
        (any iterable of ints, e.g. [4, 6] or {4, 6}; stored as a frozenset). """
        self.pattern = pattern
        self.minterms = frozenset(minterms)
        self.is_combined = False

    @classmethod
    def from_minterm(cls, value, num_vars):
        """ Create an Implicant from a minterm value and the number of variables. """
        if value < 0 or value >= (1 << num_vars):
            # n variables can represent values from 0 to (2^n - 1)
            # 1 << n represents 2^n, so raise if value is outside the range 0 to (2^n - 1)
            raise ValueError(f"Minterm value {value} does not fit in {num_vars} bits.")
        
        return cls(format(value, f'0{num_vars}b'), [value])
            # pattern: format(value, f'0{num_vars}b') gives the binary representation of value, padded with leading zeros to ensure it has num_vars bits
            # minterms: [value] creates a list containing the single minterm value
    
    def count_ones(self):
        """ Number of '1' characters in the pattern. """
        return self.pattern.count('1')
    
    def can_combine(self, other):
        """
        Check if two implicants can be combined.
        """
        if len(self.pattern) != len(other.pattern):
            return False
        
        differences = 0
        for char1, char2 in zip(self.pattern, other.pattern):
            if (char1 == '-') != (char2 == '-'):
                return False
            if char1 != char2:
                differences += 1
                if differences > 1:
                    return False
        
        return differences == 1
    
    def combine(self, other):
        """ Combine two implicants into a new one, if they can be combined. """
        if not self.can_combine(other):
            raise ValueError("Implicants cannot be combined.")

        new_pattern = ""
        for (char1, char2) in zip(self.pattern, other.pattern):
            if char1 == char2:
                new_pattern += char1
            else:
                new_pattern += "-"
        return self.__class__(new_pattern, self.minterms | other.minterms)
    
    def num_literals(self):
        """ Count the number of literals in the implicant. """
        return len(self.pattern) - self.pattern.count('-')
    
    def to_expression(self, var_names):
        """ Convert the implicant to a string expression using the provided variable names. """
        if len(var_names) != len(self.pattern):
            raise ValueError("Length of var_names must match length of pattern.")
        
        expression = ""
        for var, char in zip(var_names, self.pattern):
            if char == '1':
                expression += var
            elif char == '0':
                expression += var + "'"
        
        return expression if expression else '1'
    
    def __eq__(self, other):
        """ Check equality based on the pattern. """
        return isinstance(other, Implicant) and self.pattern == other.pattern
    
    def __hash__(self):
        """ Return the hash of the pattern. """
        return hash(self.pattern)

    def __repr__(self):
        return f"Implicant('{self.pattern}', {sorted(self.minterms)})"