# include "codexion_header.h"

int is_simulation_ended(t_sim *sim)
{
    pthread_mutex_lock(&sim->end_mutex);
    int end = sim->simulation_end;
    pthread_mutex_unlock(&sim->end_mutex);
    return end;
}

int end_simulation(t_sim *sim, int burned_out_id)
{
    pthread_mutex_lock(&sim->end_mutex);
    sim->simulation_end = 1;
    sim->burned_out_coder = burned_out_id; 
    pthread_mutex_unlock(&sim->end_mutex);
    return (1);
}

void *coder_routine(void *arg)
{
    t_coder *coder = (t_coder *)arg;

    printf("Coder %d started\n", coder->id);

    while (!is_simulation_ended(coder->sim))
    {
        printf("Coder %d requesting dongle...\n", coder->id);

        if (!request_dongle(coder))
            break;

        printf("Coder %d got dongle!\n", coder->id);

        // simular compilação
        usleep(coder->sim->time_to_compile * 1000);

        release_dongle(coder);

        printf("Coder %d released dongle\n", coder->id);

        // simular debug/refactor mais tarde
        usleep(100000); // 100ms só para teste
    }

    printf("Coder %d finished\n", coder->id);
    return NULL;
}


int start_coders(t_sim *sim)
{
    int i;

    i = 0;
    while (i < sim->number_of_coders)
    {
        t_coder *coder = &sim->coders[i];
        coder->sim = sim;

        if (pthread_create(&coder->thread, NULL, coder_routine, coder) != 0)
        {
            perror("Failed to create coder thread");
            return (0);
        }

        i++;
    }

    return (1);
}