#include "codexion_header.h"

int main(void)
{
    // argumentos de teste
    char *av[] = {
        "codexion",
        "5",      // number_of_coders
        "800",    // time_to_burnout
        "200",    // time_to_compile
        "200",    // time_to_debug
        "200",    // time_to_refactor
        "3",      // compiles_required
        "100",    // cooldown
        "fifo"    // scheduler
    };

    t_sim sim;

    if (!init_simulation(&sim, 9, av))
    {
        printf("Init failed\n");
        return 1;
    }

    printf("\n===== TEST VISUAL =====\n");
    printf("Coders:              %d\n", sim.number_of_coders);
    printf("Time to burnout:     %ld\n", sim.time_to_burnout);
    printf("Time to compile:     %ld\n", sim.time_to_compile);
    printf("Time to debug:       %ld\n", sim.time_to_debug);
    printf("Time to refactor:    %ld\n", sim.time_to_refactor);
    printf("Compiles required:   %d\n", sim.compiles_required);
    printf("Cooldown:            %ld\n", sim.cooldown);
    printf("Scheduler:           %s\n", sim.scheduler == FIFO ? "FIFO" : "EDF");
    printf("Start time:          %ld\n", sim.start_time);
    printf("Simulation end:      %d\n", sim.simulation_end);
    printf("Burned out coder:    %d\n", sim.burned_out_coder);
    printf("========================\n\n");

    printf("Allocated coders:    %p\n", (void*)sim.coders);
    printf("Allocated dongles:   %p\n", (void*)sim.dongles);

    for (int i = 0; i < sim.number_of_coders; i++)
    {
        printf("Coder %d -> state=%d compile_count=%d\n",
            sim.coders[i].id,
            sim.coders[i].state,
            sim.coders[i].compile_count);
    }

    for (int i = 0; i < sim.number_of_coders; i++)
    {
        printf("Dongle %d -> owner=%d cooldown_until=%ld\n",
            sim.dongles[i].id,
            sim.dongles[i].owner,
            sim.dongles[i].cooldown_until);
    }


    return 0;
}
