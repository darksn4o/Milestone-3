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

    for (int i = 0; i < sim->number_of_coders; i++)
    {
        pthread_mutex_lock(&sim->dongles[i].mutex);
        pthread_cond_broadcast(&sim->dongles[i].cond);
        pthread_mutex_unlock(&sim->dongles[i].mutex);
    }
    return (1);
}

void *coder_routine(void *arg)
{
    t_coder *coder = (t_coder *)arg;
    int left_dongle;
    int right_dongle;
    int first_dongle;
    int second_dongle;

    while (!is_simulation_ended(coder->sim))
    {
        left_dongle = coder->id;
        right_dongle = (coder->id + 1) % coder->sim->number_of_coders;
        first_dongle = left_dongle;
        second_dongle = right_dongle;
        if (first_dongle > second_dongle)
        {
            first_dongle = right_dongle;
            second_dongle = left_dongle;
        }

        if (!request_dongle(coder, first_dongle))
            break;

        if (first_dongle == second_dongle)
        {
            while (!is_simulation_ended(coder->sim))
                usleep(1000);
            release_dongle(coder, first_dongle);
            break;
        }

        if (!request_dongle(coder, second_dongle))
        {
            release_dongle(coder, first_dongle);
            break;
        }

        coder->last_compile_start = get_time_in_ms(coder->sim);
        coder->state = COMPILING;

        pthread_mutex_lock(&coder->sim->log_mutex);
        printf("%ld %d is compiling\n", coder->last_compile_start - coder->sim->start_time, coder->id + 1);
        pthread_mutex_unlock(&coder->sim->log_mutex);

        usleep(coder->sim->time_to_compile * 1000);

        coder->compile_count++;
        if (coder->compile_count >= coder->sim->compiles_required && !coder->counted_completion)
        {
            int should_end;

            should_end = 0;
            pthread_mutex_lock(&coder->sim->end_mutex);
            if (!coder->counted_completion)
            {
                coder->counted_completion = 1;
                coder->sim->completed_coders++;
                if (coder->sim->completed_coders >= coder->sim->number_of_coders)
                    should_end = 1;
            }
            pthread_mutex_unlock(&coder->sim->end_mutex);

            if (should_end)
                end_simulation(coder->sim, -1);
        }

        release_dongle(coder, second_dongle);
        release_dongle(coder, first_dongle);

        if (is_simulation_ended(coder->sim))
            break;

        coder->state = DEBUGGING;

        pthread_mutex_lock(&coder->sim->log_mutex);
        printf("%ld %d is debugging\n", get_time_in_ms(coder->sim) - coder->sim->start_time, coder->id + 1);
        pthread_mutex_unlock(&coder->sim->log_mutex);

        usleep(coder->sim->time_to_debug * 1000);

        if (is_simulation_ended(coder->sim))
            break;

        coder->state = REFACTORING;

        pthread_mutex_lock(&coder->sim->log_mutex);
        printf("%ld %d is refactoring\n", get_time_in_ms(coder->sim) - coder->sim->start_time, coder->id + 1);
        pthread_mutex_unlock(&coder->sim->log_mutex);

        usleep(coder->sim->time_to_refactor * 1000);
    }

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
            printf("Error: failed to create coder thread\n");
            end_simulation(sim, -1);
            while (i > 0)
            {
                i--;
                pthread_join(sim->coders[i].thread, NULL);
            }
            return (0);
        }

        i++;
    }

    return (1);
}