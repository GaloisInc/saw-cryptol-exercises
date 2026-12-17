I'd like you to rewrite the S_spec and S_Inv_spec so that they don't use expected, and instead are parameterized over i. Sort of like

let S_spec i = do {
  x <- llvm_fresh_var "x" uint16_t;
  llvm_execute_func [llvm_term x, llvm_term {{ `i: [8] }}];
  llvm_return (llvm_term {{ CrySimon32_64::S `{i} x }});
};

Then the proofs will simplify:

S_0_theorem <- llvm_verify Simon32_64 "S" [] true (S_spec 0) z3;

Also, prove only the S and S_Inv theoremes that are needed by the upstream overrides