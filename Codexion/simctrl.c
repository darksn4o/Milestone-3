/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   simctrl.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:13 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:14 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

# include "codexion_header.h"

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

    i = 0;
    pthread_mutex_lock(&sim->end_mutex);
    sim->simulation_end = 1;
    sim->burned_out_coder = burned_out_id;
    pthread_mutex_unlock(&sim->end_mutex);
    /* Wake up coders blocked while waiting for a dongle. */
    while (i < sim->number_of_coders)
    {
        pthread_mutex_lock(&sim->dongles[i].mutex);
        pthread_cond_broadcast(&sim->dongles[i].cond);
        pthread_mutex_unlock(&sim->dongles[i].mutex);
        i++;
    }
    return 1;
}
