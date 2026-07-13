#ifndef CODEXION_HEADER_H
# define CODEXION_HEADER_H

/* ======== Includes ======== */

# include <unistd.h>
# include <limits.h>
# include <stdlib.h>
# include <stdio.h>
# include <pthread.h>
# include <sys/time.h>
# include <time.h>
# include <string.h>
/* ======== Forward Declaration ======== */


typedef struct s_sim    t_sim;
typedef struct s_heap   t_heap;
typedef struct s_dongle t_dongle;
typedef struct s_coder  t_coder;

/* ======== Enum e Heap ======== */

typedef enum e_scheduler
{
    FIFO,
    EDF
} t_scheduler;

struct s_heap
{
    t_coder **coders;
    int     size;
    int     capacity;
};

typedef enum e_coder_state
{
    WAITING,
    COMPILING,
    DEBUGGING,
    REFACTORING,
    BURNED_OUT
} t_coder_state;

/* ======== Structs ======== */

typedef struct s_dongle
{
    int             id;                
    pthread_cond_t  cond;
    pthread_mutex_t mutex;
    long            last_release_time;  
    long            cooldown_until;
    int             owner;
    t_heap          *queue;
} t_dongle;

typedef struct s_coder
{
    int             id;
    int             compile_count;
    int             counted_completion;
    long            last_compile_start; 
    t_coder_state   state;
    pthread_t       thread;
    t_sim           *sim;             
} t_coder;

typedef struct s_sim
{
    int             number_of_coders;
    long            time_to_burnout;
    long            time_to_compile;
    long            time_to_debug;
    long            time_to_refactor;
    int             compiles_required;
    long            cooldown;  
    t_scheduler     scheduler;

    long            start_time;
    int             burned_out_coder;
    int             completed_coders;
    int             initialized_dongles;

    pthread_t       monitor;           
    pthread_mutex_t log_mutex;          
    pthread_mutex_t end_mutex;          

    int             simulation_end;

    t_dongle        *dongles;
    t_coder         *coders;
} t_sim;

int     is_simulation_ended(t_sim *sim);
void    destroy_simulation(t_sim *sim);

/* ======== header ======== */
/*---------- a.c ----------*/
int parse_args(t_sim *sim, int ac, char **av);
int alloc_coders(t_sim *sim);
int alloc_dongles(t_sim *sim);

/*---------- Innits.c ----------*/
void init_flags(t_sim *sim);
void init_mutexes(t_sim *sim);
void init_start_time(t_sim *sim);
void init_coders(t_sim *sim);
int init_dongles(t_sim *sim);
int init_simulation(t_sim *sim, int ac, char **av);

/*---------- Rotina.c ----------*/
void *coder_routine(void *arg);
int start_coders(t_sim *sim);
int is_simulation_ended(t_sim *sim);
int end_simulation(t_sim *sim, int burned_out_id);

/*---------- Monitor ----------*/

long get_time_in_ms(t_sim *sim);
void *monitor_routine(void *arg);

/*---------- Dongle ----------*/

void release_dongle(t_coder *coder, int dongle_id);
int request_dongle(t_coder *coder, int dongle_id);

/*---------- Fifo ----------*/

t_heap *heap_create(int capacity);
void heap_push_fifo(t_heap *h, t_coder *coder);
t_coder *heap_pop_fifo(t_heap *h);

/*---------- get ----------*/

long get_deadline(t_coder *coder);
void heap_push_edf(t_heap *h, t_coder *coder);
t_coder *heap_pop_edf(t_heap *h);



#endif
