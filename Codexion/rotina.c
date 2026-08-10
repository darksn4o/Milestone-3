# include "codexion_header.h"

static void log_event(t_sim *sim, int coder_id, const char *message)
{
    long timestamp;

    timestamp = get_timestamp_ms() - sim->start_time;
    pthread_mutex_lock(&sim->log_mutex);
    printf("%ld %d %s\n", timestamp, coder_id, message);
    pthread_mutex_unlock(&sim->log_mutex);
}

t_coder_state coder_get_state(t_coder *coder)
{
    t_coder_state state;

    pthread_mutex_lock(&coder->sim->state_mutex);
    state = coder->state;
    pthread_mutex_unlock(&coder->sim->state_mutex);
    return state;
}

void coder_set_state(t_coder *coder, t_coder_state state)
{
    pthread_mutex_lock(&coder->sim->state_mutex);
    coder->state = state;
    pthread_mutex_unlock(&coder->sim->state_mutex);
}

int coder_get_compile_count(t_coder *coder)
{
    int count;

    pthread_mutex_lock(&coder->sim->state_mutex);
    count = coder->compile_count;
    pthread_mutex_unlock(&coder->sim->state_mutex);
    return count;
}

void coder_inc_compile_count(t_coder *coder)
{
    pthread_mutex_lock(&coder->sim->state_mutex);
    coder->compile_count++;
    pthread_mutex_unlock(&coder->sim->state_mutex);
}

long coder_get_last_compile_start(t_coder *coder)
{
    long value;

    pthread_mutex_lock(&coder->sim->state_mutex);
    value = coder->last_compile_start;
    pthread_mutex_unlock(&coder->sim->state_mutex);
    return value;
}

void coder_set_last_compile_start(t_coder *coder, long value)
{
    pthread_mutex_lock(&coder->sim->state_mutex);
    coder->last_compile_start = value;
    pthread_mutex_unlock(&coder->sim->state_mutex);
}

static int pick_dongles(t_coder *coder)
{
    t_sim *sim = coder->sim;

    if (coder->id % 2 == 0)
    {
        coder->first_dongle = coder->id;
        coder->second_dongle = (coder->id == 1) ? sim->number_of_coders : coder->id - 1;
    }
    else
    {
        coder->first_dongle = (coder->id == 1) ? sim->number_of_coders : coder->id - 1;
        coder->second_dongle = coder->id;
    }
    return 1;
}

int start_coders(t_sim *sim)
{
    int i = 0;

    while (i < sim->number_of_coders)
    {
        if (pthread_create(&sim->coders[i].thread, NULL, coder_routine, &sim->coders[i]) != 0)
        {
            printf("Error: failed to create coder thread %d\n", i);
            return 0;
        }
        i++;
    }

    if (pthread_create(&sim->monitor, NULL, monitor_routine, sim) != 0)
    {
        printf("Error: failed to create monitor thread\n");
        return 0;
    }

    i = 0;
    while (i < sim->number_of_coders)
    {
        pthread_join(sim->coders[i].thread, NULL);
        i++;
    }
    pthread_join(sim->monitor, NULL);
    return 1;
}

void *coder_routine(void *arg)
{
    t_coder *coder = (t_coder *)arg;
    t_sim *sim = coder->sim;

    while (!is_simulation_ended(sim) && coder_get_state(coder) != BURNED_OUT)
    {
        coder_set_state(coder, WAITING);
        pick_dongles(coder);

        if (!request_dongle(coder, coder->first_dongle) || !request_dongle(coder, coder->second_dongle))
        {
            if (coder->first_dongle != -1)
                release_dongle(coder, coder->first_dongle);
            if (coder->second_dongle != -1)
                release_dongle(coder, coder->second_dongle);
            coder->first_dongle = -1;
            coder->second_dongle = -1;
            continue;
        }

        coder_set_state(coder, COMPILING);
        coder_set_last_compile_start(coder, get_timestamp_ms());
        log_event(sim, coder->id, "is compiling");

        usleep(sim->time_to_compile * 1000);
        coder_inc_compile_count(coder);

        coder_set_state(coder, DEBUGGING);
        log_event(sim, coder->id, "is debugging");
        usleep(sim->time_to_debug * 1000);

        coder_set_state(coder, REFACTORING);
        log_event(sim, coder->id, "is refactoring");
        usleep(sim->time_to_refactor * 1000);

        release_dongle(coder, coder->first_dongle);
        release_dongle(coder, coder->second_dongle);
        coder->first_dongle = -1;
        coder->second_dongle = -1;
        coder_set_state(coder, WAITING);

        if (coder_get_compile_count(coder) >= sim->compiles_required)
            break;
    }

    if (coder_get_state(coder) != BURNED_OUT)
        coder_set_state(coder, WAITING);
    return NULL;
}

int is_simulation_ended(t_sim *sim)
{
    int ended;

    pthread_mutex_lock(&sim->end_mutex);
    ended = sim->simulation_end;
    pthread_mutex_unlock(&sim->end_mutex);
    return ended;
}

int end_simulation(t_sim *sim, int burned_out_id)
{
    int i = 0;

    pthread_mutex_lock(&sim->end_mutex);
    sim->simulation_end = 1;
    sim->burned_out_coder = burned_out_id;
    pthread_mutex_unlock(&sim->end_mutex);

    while (i < sim->number_of_coders)
    {
        pthread_mutex_lock(&sim->dongles[i].mutex);
        pthread_cond_broadcast(&sim->dongles[i].cond);
        pthread_mutex_unlock(&sim->dongles[i].mutex);
        i++;
    }
    return 1;
}
