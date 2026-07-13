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

int parse_args(t_sim *sim, int ac, char **av)
{
    if (ac < 9)
    {
        printf("Error: invalid arguments\n");
        return (0);
    }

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
    return (1);
}

int alloc_coders(t_sim *sim)
{
    sim->coders = malloc(sizeof(t_coder) * sim->number_of_coders);
    if (!sim->coders)
    {
        printf("Error: malloc failed\n");
        return (0);
    }
    return (1);
}

int alloc_dongles(t_sim *sim)
{
    sim->dongles = malloc(sizeof(t_dongle) * sim->number_of_coders);
    if (!sim->dongles)
    {
        printf("Error: malloc failed\n");
        return (0);
    }
    return (1);
}

