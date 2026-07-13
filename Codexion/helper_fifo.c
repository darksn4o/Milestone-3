# include "codexion_header.h"

t_heap *heap_create(int capacity)
{
    t_heap *h = malloc(sizeof(t_heap));
    if (!h)
        return NULL;

    h->coders = malloc(sizeof(t_coder *) * capacity);
    if (!h->coders)
    {
        free(h);
        return NULL;
    }

    h->size = 0;
    h->capacity = capacity;
    return h;
}

void heap_push_fifo(t_heap *h, t_coder *coder)
{
    if (h->size >= h->capacity)
        return;

    h->coders[h->size] = coder;
    h->size++;
}

t_coder *heap_pop_fifo(t_heap *h)
{
    if (h->size == 0)
        return NULL;

    t_coder *first = h->coders[0];

    // shift left
    for (int i = 1; i < h->size; i++)
        h->coders[i - 1] = h->coders[i];

    h->size--;
    return first;
}
