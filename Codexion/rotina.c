# include "codexion_header.h"

int start_coders(t_sim *sim)
{
    int i;
    i = 0; 
    //  Criar threads para cada coder
    while (i < sim->number_of_coders)
    {
        if (pthread_create(&sim->coders[i].thread, NULL, coder_routine, &sim->coders[i]) != 0)
        {
            printf("Error: failed to create coder thread %d\n", i);
            return 0;
        }
        i++;
    }

    //  Criar thread do monitor
    if (pthread_create(&sim->monitor, NULL, monitor_routine, sim) != 0)
    {
        printf("Error: failed to create monitor thread\n");
        return 0;
    }
    i =0;
    //  Esperar que todos os coders terminem
    while (i < sim->number_of_coders)
    {
        pthread_join(sim->coders[i].thread, NULL);
        i++;
    }

    // Esperar que o monitor termine
    pthread_join(sim->monitor, NULL);

    return 1;
}

void *coder_routine(void *arg)
{
    //  vamos receber o coder e a simulacão 
    t_coder *coder = (t_coder *)arg;
    t_sim   *sim = coder->sim;

    // A simulação só deve parar por burnout ou interrupção externa.
    while (!is_simulation_ended(sim) && coder->state != BURNED_OUT)
    {
        printf("DEBUG: compile_count=%d, compiles_required=%d\n",
        coder->compile_count, sim->compiles_required);

        if (!request_dongle(coder))
            break;

        coder->state = COMPILING;
        coder->last_compile_start = get_timestamp_ms(); // depois vais usar tempo atual
        printf("Coder %d: compilando\n", coder->id);

        //  faz simulacoes de cada acao que sera executada pelo coder 
        usleep(sim->time_to_compile * 1000);
        coder->compile_count++;

        coder->state = DEBUGGING;
        printf("Coder %d: debug\n", coder->id);
        usleep(sim->time_to_debug * 1000);

        coder->state = REFACTORING;
        printf("Coder %d: refactor\n", coder->id);
        usleep(sim->time_to_refactor * 1000);

        //  libera o dongle para outro coder
        release_dongle(coder);

        coder->state = WAITING;
    }
    return NULL;
}

//  Função para verificar se a simulação terminou
//  ela vai funcionar como uma porta para deixar
//  as threads saberem se a simulação terminou ou não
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
    int i;
    pthread_mutex_lock(&sim->end_mutex); // impede que outras threads mudem o estado da simulação enquanto estamos atualizando
    sim->simulation_end = 1; // sinaliza que a simulação terminou
    sim->burned_out_coder = burned_out_id; // guarda o id do coder que queimou
    pthread_mutex_unlock(&sim->end_mutex);

    // acordar todos os dongles
    i = 0;
    while (i < sim->number_of_coders)
    {
        pthread_mutex_lock(&sim->dongles[i].mutex);
        pthread_cond_broadcast(&sim->dongles[i].cond);
        pthread_mutex_unlock(&sim->dongles[i].mutex);
        i++;
    }

    return 1;
}
