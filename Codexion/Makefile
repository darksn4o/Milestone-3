# Program name
NAME = codexion

# Object directory
OBJDIR = obj

# Source files (match the actual files present in the project)
SRCS = codexion.c helper_a.c allocs.c innits.c \
       dongle.c monitor.c rotina.c heap.c \
       state.c simctrl.c time.c heap_utils.c

# Generated objects inside obj/
OBJS = $(patsubst %.c,$(OBJDIR)/%.o,$(SRCS))

# Compiler and flags
CC ?= cc
CFLAGS ?= -Wall -Wextra -Werror -pthread

# Remove commands
RM = rm -f
RMDIR = rm -rf

# Rules
all: $(NAME)

$(NAME): $(OBJS)
	$(CC) $(CFLAGS) $(OBJS) -o $(NAME)

$(OBJDIR)/%.o: %.c codexion_header.h
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	$(RMDIR) $(OBJDIR)

fclean: clean
	$(RM) $(NAME)

re: fclean all

.PHONY: all clean fclean re
