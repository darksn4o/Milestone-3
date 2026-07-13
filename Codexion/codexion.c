# include "codexion_header.h"

int main(int ac, char **av)
{
    t_sim sim;
    int i;

    memset(&sim, 0, sizeof(sim));

    if (!init_simulation(&sim, ac, av))
        return 1;

    if (sim.compiles_required == 0)
    {
        destroy_simulation(&sim);
        return 0;
    }

    if (pthread_create(&sim.monitor, NULL, monitor_routine, &sim) != 0)
    {
        printf("Error: failed to create monitor thread\n");
        destroy_simulation(&sim);
        return 1;
    }

    if (!start_coders(&sim))
    {
        pthread_join(sim.monitor, NULL);
        destroy_simulation(&sim);
        return 1;
    }

    pthread_join(sim.monitor, NULL);

    i = 0;
    while (i < sim.number_of_coders)
    {
        pthread_join(sim.coders[i].thread, NULL);
        i++;
    }

    destroy_simulation(&sim);

    return 0;
}
