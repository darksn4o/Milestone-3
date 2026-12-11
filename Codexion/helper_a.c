/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   helper_a.c                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:00 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:01 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

# include "codexion_header.h"

static int is_integer(const char *s)
{
	int i;

	/* only digits: no sign, dot or trailing chars; cap length for atoi */
	if (!s || s[0] == '\0' || strlen(s) > 10)
		return 0;
	i = 0;
	while (s[i])
	{
		if (s[i] < '0' || s[i] > '9')
			return 0;
		i++;
	}
	return 1;
}

static int helper_ver_parse(t_args *args, int ac, char **av)
{
	if (ac != 9)
		return 0;
	if (!is_integer(av[1]) || !is_integer(av[2])
		|| !is_integer(av[3]) || !is_integer(av[4])
		|| !is_integer(av[5]) || !is_integer(av[6])
		|| !is_integer(av[7]))
		return 0;
	args->number_of_coders = atoi(av[1]);
	args->time_to_burnout = (long)atoi(av[2]);
	args->time_to_compile = (long)atoi(av[3]);
	args->time_to_debug = (long)atoi(av[4]);
	args->time_to_refactor = (long)atoi(av[5]);
	args->compiles_required = atoi(av[6]);
	args->cooldown = (long)atoi(av[7]);
	if (strcmp(av[8], "edf") == 0)
		args->scheduler = EDF;
	else if (strcmp(av[8], "fifo") == 0)
		args->scheduler = FIFO;
	else
		return 0;
	return 1;
}

static int validate_args(t_args *a)
{
	if (a->number_of_coders <= 0 || a->time_to_burnout <= 0
		|| a->time_to_compile <= 0 || a->time_to_debug <= 0
		|| a->time_to_refactor <= 0 || a->compiles_required < 0
		|| a->cooldown < 0)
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
