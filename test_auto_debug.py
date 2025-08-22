#!/usr/bin/env python3
"""
Test script to demonstrate autonomous debugging capabilities
"""

# This file intentionally has various issues for testing

import os
import sys

def buggy_function(x, y):
    # Missing docstring
    result = x / y  # Potential division by zero
    unused_var = "this is never used"
    return result

def another_function():
    pass  # Empty function

class MyClass:
    # Missing docstring
    def __init__(self):
        self.value = eval("2 + 2")  # Security vulnerability

def performance_issue():
    """Function with performance issues"""
    data = [1, 2, 3, 4, 5]
    for i in range(len(data)):  # Inefficient loop
        print(data[i])

# Syntax issues (commented out to avoid breaking the file)
# if x = 5:  # Should be ==
#     print("error")

if __name__ == "__main__":
    buggy_function(10, 0)  # This will crash
    another_function()
    obj = MyClass()
    performance_issue()