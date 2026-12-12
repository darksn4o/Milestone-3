/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   codexion.c                                         :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:19:46 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:20:01 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

static int	start_coders(t_sim *sim)
{
	int	i;
	int	ok;

	i = 0;
	while (i < sim->number_of_coders && pthread_create(&sim->coders[i].thread,
			NULL, coder_routine, &sim->coders[i]) == 0)
		i++;
	ok = (i == sim->number_of_coders);
	if (ok && pthread_create(&sim->monitor, NULL, monitor_routine, sim) != 0)
		ok = 0;
	if (!ok)
	{
		printf("Error: failed to start threads\n");
		end_simulation(sim, -1);
	}
	while (i > 0)
	{
		i--;
		pthread_join(sim->coders[i].thread, NULL);
	}
	if (ok)
		pthread_join(sim->monitor, NULL);
	return (ok);
}

int	main(int ac, char **av)
{
	t_sim	*sim;

	sim = malloc(sizeof(t_sim));
	if (!sim)
		return (1);
	if (!init_simulation(sim, ac, av))
	{
		free(sim);
		return (1);
	}
	if (!start_coders(sim))
	{
		cleanup_simulation(sim);
		free(sim);
		return (1);
	}
	cleanup_simulation(sim);
	free(sim);
	return (0);
}
