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

	i = 0;
	while (i < sim->number_of_coders && pthread_create(&sim->coders[i].thread,
			NULL, coder_routine, &sim->coders[i]) == 0)
		i++;
	if (i == sim->number_of_coders
		&& pthread_create(&sim->monitor, NULL, monitor_routine, sim) != 0)
		i = -1;
	if (i == -1)
	{
		printf("Error: failed to start threads\n");
		end_simulation(sim, -1);
	}
	while (i > 0)
	{
		i--;
		pthread_join(sim->coders[i].thread, NULL);
	}
	if (i > 0)
		pthread_join(sim->monitor, NULL);
	return (i == sim->number_of_coders);
}

int	main(int ac, char **av)
{
	t_sim	sim;

	if (!init_simulation(&sim, ac, av))
		return (1);
	if (!start_coders(&sim))
	{
		cleanup_simulation(&sim);
		return (1);
	}
	cleanup_simulation(&sim);
	return (0);
}
