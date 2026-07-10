# include "codexion_header.h"

static int parse_scheduler(t_sim *sim, char *arg)
{
    if (strcmp(arg, "fifo") == 0)
        sim->scheduler =  FIFO;
    else if (strcmp(arg, "edf") == 0)
        sim->scheduler =  EDF;
    else 
        return (0);
    return (1);
}

int init_simulation(t_sim *sim, char **av)
{
    struct timeval tv;

    sim->number_of_coders = atoi(av[1]);
    sim->time_to_burnout = atol(av[2]);
    sim->time_to_compile = atol(av[3]);
    sim->time_to_debug = atol(av[4]);
    sim->time_to_refactor = atol(av[5]);
    sim->compiles_required = atoi(av[6]);
    sim->cooldown = atol(av[7]);
    if (!parse_scheduler(sim, av[8]))
    {
        printf("Error: invalid scheduler (use fifo or edf)\n");
        return (0);
    }

    if(sim->number_of_coders <= 0 || sim->time_to_burnout <= 0
        || sim->time_to_compile <= 0 || sim->time_to_debug <= 0
        || sim->time_to_refactor <= 0 || sim->compiles_required <= 0
        || sim->cooldown < 0)
    {
        printf("Error: invalid arguments\n");
        return (0);
    }
    sim->simulation_end = 0;
    sim->burned_out_coder = -1;

    pthread_mutex_init(&sim->log_mutex, NULL);
    pthread_mutex_init(&sim->end_mutex, NULL);
    
    gettimeofday(&tv, NULL);
    sim->start_time = tv.tv_sec * 1000 + tv.tv_usec / 1000;

    sim->coders = malloc(sizeof(t_coder) * sim->number_of_coders);
    if (!sim->coders)
    {
        printf("Error: malloc failed\n");
        return (0);
    }

    sim->dongles = malloc(sizeof(t_dongle) * sim->number_of_coders);
    if (!sim->dongles)
    {
        printf("Error: malloc failed\n");
        return (0);
    }
    for (int i = 0; i < sim->number_of_coders; i++)
    {
        sim->coders[i].id = i;
        sim->coders[i].compile_count = 0;
        sim->coders[i].last_compile_start = sim->start_time;
        sim->coders[i].state = WAITING;
        sim->coders[i].sim = sim;
    }
    for (int i = 0; i < sim->number_of_coders; i++)
    {
        sim->dongles[i].id = i;
        sim->dongles[i].owner = -1;
        sim->dongles[i].last_release_time = sim->start_time;
        sim->dongles[i].cooldown_until = sim->start_time;

        pthread_mutex_init(&sim->dongles[i].mutex, NULL);
        pthread_cond_init(&sim->dongles[i].cond, NULL);

        sim->dongles[i].queue = NULL; // heap vem depois
    }



    return (1);
}

