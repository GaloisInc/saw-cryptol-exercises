CLANG ?= clang
SAW ?= saw
CRYPTOL ?= cryptol
# Upstream modules use names relative to the cryptol-specs repository root.
export CRYPTOLPATH := $(CURDIR)/cryptol-specs$(if $(CRYPTOLPATH),:$(CRYPTOLPATH))
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Wpedantic -Werror
# Keep functions available for SAW overrides and use a portable LLVM target.
BCFLAGS ?= -std=c11 -O0 -g -emit-llvm -c -target x86_64-unknown-linux-gnu

.PHONY: all bitcode test check-submodule check-spec verify verify-exercise clean

all: test verify

bitcode: aes_round_ex/aes_round.bc aes_round_sol/aes_round.bc

%/aes_round.bc: %/aes_round.c %/aes_round.h
	$(CLANG) $(BCFLAGS) $< -o $@

test_aes_round_ex: tests/test_aes_round.c aes_round_ex/aes_round.c aes_round_ex/aes_round.h
	$(CC) $(CFLAGS) -Iaes_round_ex tests/test_aes_round.c aes_round_ex/aes_round.c -o $@

test_aes_round_sol: tests/test_aes_round.c aes_round_sol/aes_round.c aes_round_sol/aes_round.h
	$(CC) $(CFLAGS) -Iaes_round_sol tests/test_aes_round.c aes_round_sol/aes_round.c -o $@

test: test_aes_round_ex test_aes_round_sol
	./test_aes_round_ex
	./test_aes_round_sol

check-submodule:
	@test -f cryptol-specs/Primitive/Symmetric/Cipher/Block/AES/Instantiations/AES128.cry || \
		{ echo "Initialize the reference: git submodule update --init --recursive"; exit 1; }

check-spec: check-submodule
	$(CRYPTOL) --stop-on-error --command ':load aes_round_sol/aes_round.cry' \
		--command ':check roundExample' --command ':check stagesExample'

verify: check-submodule aes_round_sol/aes_round.bc
	cd aes_round_sol && $(SAW) aes_round.saw

verify-exercise: check-submodule aes_round_ex/aes_round.bc
	cd aes_round_ex && $(SAW) aes_round.saw

clean:
	$(RM) aes_round_ex/aes_round.bc aes_round_sol/aes_round.bc \
		test_aes_round_ex test_aes_round_sol
