Your task is to create a C implementation of the block cipher SIMON that is functionally equivalent to a Cryptol specification. The Cryptol spec is available in cryptol-specs/Primitive/Symmetric/Cipher/Block/Simon/Specification.cry, with particular instances in cryptol-specs/Primitive/Symmetric/Cipher/Block/Simon/Instantiations/*. Verification of functional equivalence with Cryptol will be done with SAW.

We will start with SIMON 32/64. Create the C implementation and SAW proof of equivalence in the vibe-simon directory.

Your workflow is as follows:

1. Write specifications stating the functional equivlance of the C implementation encrypt and decrypt functions with the Cryptol specification of encrypt and decrypt in SAW. This is the "top-level" goal.
    - Await human review of this specification.
    - When this specification is approved, proceed to step 2.
2. Write the implementation and prove the theorem in Step 1. The exact approach is left to you. Guidelines below.
    - Structure the implementation so that it syntactically matches the Cryptol.
        - E.g., C should include the same function boundaries as Cryptol.
        - Properties may be omitted.
        - The C implementation should be a single file.
    - Prove functional equivalence of each subfunction to the Cryptol equivalent.
        - E.g., the C function R should be proven equivalent to Cryptol R.
        - You do not need human approval for these specs.
        - Use only safe tactics (e.g., no use of admit, or commands marked unsafe).
        - Prefer to use solver tactics (e.g., z3) with overrides and uninterpreted functions.
    - Separate the following into separate SAW scripts:
        - The "top-level" spec and proof.
        - The "other" specifications.
        - The "other" proofs.

Bias toward caution over speed. Don't assume. Don't hide confusion. Surface tradeoffs.

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

Good luck!
