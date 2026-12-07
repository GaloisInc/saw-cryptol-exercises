SAW ?= saw
SAW_RUSTC ?= saw-rustc
CARGO ?= cargo
CONTAINER_RUNTIME ?= podman
MIR_JSON_IMAGE ?= ghcr.io/galoisinc/mir-json:11
MIR_FLAGS = --edition=2021 --crate-name speck128_256 -o Speck128_256

.PHONY: verify mir mir-container verify-container test

verify: Speck128_256.linked-mir.json
	$(SAW) Speck.saw

mir: Speck128_256.linked-mir.json

Speck128_256.linked-mir.json: Speck128_256.rs
	$(SAW_RUSTC) $(MIR_FLAGS) Speck128_256.rs

# The container includes the matching compiler and translated Rust libraries.
mir-container:
	$(CONTAINER_RUNTIME) run --rm --userns=keep-id \
		--volume "$(CURDIR):/work" --workdir /work \
		--entrypoint /home/mir-json/.cargo/bin/saw-rustc \
		$(MIR_JSON_IMAGE) $(MIR_FLAGS) Speck128_256.rs

verify-container: mir-container
	$(SAW) Speck.saw

test:
	$(CARGO) test
