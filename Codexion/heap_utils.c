/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   heap_utils.c                                       :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:22:49 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:25 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

long	coder_priority(t_coder *coder)
{
    if (coder->sim->scheduler == FIFO)
        return (coder->request_time);
    return coder_deadline(coder);
}

int coder_comes_first(t_coder *a, t_coder *b)
{
    long pa;
    long pb;

    pa = coder_priority(a);
    pb = coder_priority(b);
    if (pa != pb)
        return (pa < pb);
    return (a->id < b->id);
}

static void sift_down(t_heap *h, int i)
{
    int child;
    t_coder *tmp;

    while (2 * i + 1 < h->size)
    {
        child = 2 * i + 1;
        if (child + 1 < h->size
            && coder_comes_first(h->coders[child + 1], h->coders[child]))
            child = child + 1;
        if (!coder_comes_first(h->coders[child], h->coders[i]))
            break ;
        tmp = h->coders[i];
        h->coders[i] = h->coders[child];
        h->coders[child] = tmp;
        i = child;
    }
}

/* Remove one coder wherever it is (a request that gave up). */
void heap_remove(t_heap *h, t_coder *coder)
{
    int i;

    i = 0;
    while (i < h->size && h->coders[i] != coder)
        i++;
    if (i == h->size)
        return ;
    h->size--;
    h->coders[i] = h->coders[h->size];
    /* Reheapify from the bottom: order is restored everywhere. */
    i = h->size / 2;
    while (i > 0)
    {
        i--;
        sift_down(h, i);
    }
}
