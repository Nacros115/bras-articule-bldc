CORE=../firmware_core
SRC=$(filter-out $(CORE)/gripper.c,$(wildcard $(CORE)/*.c))
CFLAGS=-O2 -Wall -Wextra -std=c11 -D_GNU_SOURCE -I$(CORE)

all: sim sim6 pince

# bras 3 axes (configuration FPB-RA6T3)
sim: sim_main.c $(wildcard $(CORE)/*.c) $(wildcard $(CORE)/*.h)
	gcc $(CFLAGS) sim_main.c $(SRC) -lm -o sim
	./sim

# bras 5 axes + pince (WITH_WRIST=1 : carte a 18 sorties PWM)
sim6: sim_main.c $(wildcard $(CORE)/*.c) $(wildcard $(CORE)/*.h)
	gcc $(CFLAGS) -DWITH_WRIST=1 sim_main.c $(CORE)/*.c -lm -o sim6
	./sim6

pince: test_pince.c $(CORE)/gripper.c $(CORE)/gripper.h
	gcc $(CFLAGS) test_pince.c $(CORE)/gripper.c -lm -o tp
	./tp

clean:
	rm -f sim sim6 tp
