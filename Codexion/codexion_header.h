#ifndef CODEXION_HEADER_H
# define CODEXION_HEADER_H

/* ======== Includes ======== */

# include <unistd.h>
# include <limits.h>
# include <stdlib.h>
# include <stdio.h>
# include <pthread.h>
# include <sys/time.h>
# include <string.h>
/* ======== Forward Declaration ======== */


typedef struct s_sim    t_sim;
typedef struct s_heap   t_heap;
typedef struct s_dongle t_dongle;
typedef struct s_coder  t_coder;
typedef struct s_args   t_args;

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
    long            last_compile_start; 
    t_coder_state   state;
    pthread_t       thread;
    t_sim           *sim;             
} t_coder;

typedef struct s_args
{
    int             number_of_coders;
    long            time_to_burnout;
    long            time_to_compile;
    long            time_to_debug;
    long            time_to_refactor;
    int             compiles_required;
    long            cooldown;
    t_scheduler     scheduler;
} t_args;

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

    pthread_t       monitor;           
    pthread_mutex_t log_mutex;          
    pthread_mutex_t end_mutex;          

    int             simulation_end;

    t_dongle        *dongles;
    t_coder         *coders;
} t_sim;

int     is_simulation_ended(t_sim *sim);
long    get_timestamp_ms(void);

/* ======== header ======== */
/*---------- a.c ----------*/
int parse_args(t_sim *sim, int ac, char **av);  //  feito

/*---------- allocs.c ----------*/
int alloc_coders(t_sim *sim);   //  feito
int alloc_dongles(t_sim *sim);  //  feito

/*---------- innits.c ----------*/
void init_flags(t_sim *sim);    // feito
void init_mutexes(t_sim *sim);  // feito
void init_coders(t_sim *sim);   // feito
void init_dongles(t_sim *sim);  // feito
int init_simulation(t_sim *sim, int ac, char **av); // feito

/*---------- rotina.c ----------*/
void *coder_routine(void *arg); // feito
int start_coders(t_sim *sim);   // feito
int is_simulation_ended(t_sim *sim); // feito
int end_simulation(t_sim *sim, int burned_out_id); // feito

/*---------- monitor ----------*/

void *monitor_routine(void *arg); // feito

/*---------- dongle ----------*/

void release_dongle(t_coder *coder);
int request_dongle(t_coder *coder);

#endif
