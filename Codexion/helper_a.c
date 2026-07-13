# include "codexion_header.h"

static int parse_long_value(const char *str, long *value, int allow_zero)
{
    long parsed;
    int i;

    if (!str || *str == '\0')
        return (0);
    parsed = 0;
    i = 0;
    while (str[i] != '\0')
    {
        if (str[i] < '0' || str[i] > '9')
            return (0);
        if (parsed > (LONG_MAX - (str[i] - '0')) / 10)
            return (0);
        parsed = parsed * 10 + (str[i] - '0');
        i++;
    }
    if (!allow_zero && parsed == 0)
        return (0);
    *value = parsed;
    return (1);
}

static int parse_positive_long(const char *str, long *value)
{
    if (!parse_long_value(str, value, 0))
        return (0);
    return (1);
}

static int parse_positive_int(const char *str, int *value)
{
    long parsed;

    if (!parse_positive_long(str, &parsed))
        return (0);
    if (parsed > INT_MAX)
        return (0);
    *value = (int)parsed;
    return (1);
}

static int parse_non_negative_int(const char *str, int *value)
{
    long parsed;

    if (!parse_long_value(str, &parsed, 1))
        return (0);
    if (parsed > INT_MAX)
        return (0);
    *value = (int)parsed;
    return (1);
}

static int parse_non_negative_long(const char *str, long *value)
{
    if (!parse_long_value(str, value, 1))
        return (0);
    return (1);
}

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
    if (ac != 9)
    {
        printf("Error: invalid arguments\n");
        return (0);
    }

    if (!parse_positive_int(av[1], &sim->number_of_coders)
        || !parse_positive_long(av[2], &sim->time_to_burnout)
        || !parse_positive_long(av[3], &sim->time_to_compile)
        || !parse_positive_long(av[4], &sim->time_to_debug)
        || !parse_positive_long(av[5], &sim->time_to_refactor)
        || !parse_non_negative_int(av[6], &sim->compiles_required)
        || !parse_non_negative_long(av[7], &sim->cooldown))
    {
        printf("Error: invalid arguments\n");
        return (0);
    }
    if (!parse_scheduler(sim, av[8]))
    {
        printf("Error: invalid scheduler (use fifo or edf)\n");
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

