# include "codexion_header.h"

int main(int ac, char **av)
{
    t_sim sim;

    if (ac != 9)
        return 1;

    if (!init_simulation(&sim, ac, av))
        return 1;

    if (!start_coders(&sim))
        return 1;

    // por agora, só espera um pouco e termina
    usleep(1000000); // 1 segundo

    // criar monitor
    if (pthread_create(&sim.monitor, NULL, monitor_routine, &sim) != 0)
    {
        printf("Error: failed to create monitor thread\n");
        return 1;
    }

    // esperar monitor terminar
    pthread_join(sim.monitor, NULL);

    // esperar coders terminarem
    int i;
    i = 0;
    while (i < sim.number_of_coders)
    {
        pthread_join(sim.coders[i].thread, NULL);
        i++;
    }

    return 0;
}
