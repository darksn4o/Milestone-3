# include "codexion_header.h"

// Here we check the number of arguments and parse them into the args structure. 
// If the number of arguments is incorrect or if any argument is invalid, 
// we return 0 to indicate failure.
// Otherwise, we return 1 to indicate success. 
static int helper_ver_parse(t_args *args, int ac, char **av)
{
    if (ac != 8)
        return 0;
    // Parse the command line arguments and store them in the args structure
    args->number_of_coders = atoi(av[1]);
    args->time_to_burnout = atol(av[2]);
    args->time_to_compile = atol(av[3]);
    args->time_to_debug = atol(av[4]);
    args->time_to_refactor = atol(av[5]);
    args->compiles_required = atoi(av[6]);
    args->cooldown = atol(av[7]);
    args->scheduler = FIFO;
    return 1;
}

static int validate_args(t_args *a)
{
    // Se os argumentos passados estao de acordo com as normas respetivas
    // Os argumentos nunca podem ser maiores que zero pois se nao tem de passar
    // erro
    if (
    a->number_of_coders <= 0 || 
        a->time_to_burnout <= 0 || 
        a->time_to_compile <= 0 || 
        a->time_to_debug <= 0 || 
        a->time_to_refactor <= 0 || 
        a->compiles_required < 0 || 
        a->cooldown < 0
    )
        return 0;
    return 1;
}

static void load_args_into_sim(t_sim *sim, t_args *args)
{
    sim->number_of_coders = args->number_of_coders;
    sim->time_to_burnout = args->time_to_burnout;
    sim->time_to_compile = args->time_to_compile;
    sim->time_to_debug = args->time_to_debug;
    sim->time_to_refactor = args->time_to_refactor;
    sim->compiles_required = args->compiles_required;
    sim->cooldown = args->cooldown;
    sim->scheduler = args->scheduler;
}

int parse_args(t_sim *sim, int ac, char **av)
{
    t_args args;

    if (!helper_ver_parse(&args, ac, av))
    {
        printf("Error: Invalid arguments.\n");
        return 0;
    }
    if (!validate_args(&args))
    {
        printf("Error: Invalid argument\n");
        return 0;
    }
    load_args_into_sim(sim, &args);
    return 1;
}
