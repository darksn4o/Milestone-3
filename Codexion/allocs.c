# include "codexion_header.h"

/*
Isto ira servir para alocar espaco
na memoria, em forma de array
para que quando chamemos a funcao 
ela faca

./codexion 5 ....
coder[0]
coder[1]
coder[2]
coder[3]
coder[4]

ou seja um bloco dde memoria de 
5 coders diferentes 
*/

int alloc_coders(t_sim *sim)
{
    int i;
    sim->coders = malloc(sizeof(t_coder) * sim->number_of_coders);
    if(!sim->coders)
        return 0;

    i = 0; 
    while(i < sim->number_of_coders)
    {
        sim->coders[i].id = i;
        sim->coders[i].compile_count = 0;
        sim->coders[i].last_compile_start = 0;
        sim->coders[i].state = WAITING;
        sim->coders[i].sim = sim;
        i++;
    }
    return 1;
}

int alloc_dongles(t_sim *sim)
{
    int i;
    sim->dongles = malloc(sizeof(t_dongle) * sim->number_of_coders);
    if (!sim->dongles)
        return 0;

    i = 0;
    while (i < sim->number_of_coders)
    {
        sim->dongles[i].id = i;
        sim->dongles[i].owner = -1;
        sim->dongles[i].last_release_time = 0;
        sim->dongles[i].cooldown_until = 0;
        sim->dongles[i].queue = NULL;

        pthread_mutex_init(&sim->dongles[i].mutex, NULL);
        pthread_cond_init(&sim->dongles[i].cond, NULL);
        i++;
    }
    return 1;
}
