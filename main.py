import pygame
from pygame.locals import *
import OpenGL.GL as gl
import OpenGL.GLU as glu
import random
import sys

# Game Constants
WIDTH, HEIGHT = 800, 600
LANE_WIDTH = 3.0
LANES = [-LANE_WIDTH, 0, LANE_WIDTH]
GRAVITY = -0.02
JUMP_FORCE = 0.4
START_SPEED = 0.4

class Player:
    def __init__(self):
        self.lane = 1 # 0: left, 1: middle, 2: right
        self.target_x = LANES[self.lane]
        self.x = self.target_x
        self.y = 1.0 # Base Y position (ground level)
        self.z = -5.0 # Fixed Z position
        self.vy = 0.0
        self.is_jumping = False
        self.is_ducking = False
        self.duck_timer = 0
        
        # Player size
        self.width = 1.0
        self.height = 2.0
        self.depth = 1.0

    def update(self):
        # Smooth horizontal movement
        self.x += (self.target_x - self.x) * 0.2
        
        # Gravity & Jumping
        self.vy += GRAVITY
        self.y += self.vy
        
        if self.y < 1.0:
            self.y = 1.0
            self.vy = 0.0
            self.is_jumping = False
            
        # Ducking mechanic
        if self.is_ducking:
            self.height = 1.0
            self.duck_timer -= 1
            if self.duck_timer <= 0:
                self.is_ducking = False
                self.height = 2.0
        else:
            self.height = 2.0

    def jump(self):
        if not self.is_jumping and not self.is_ducking:
            self.vy = JUMP_FORCE
            self.is_jumping = True

    def duck(self):
        if not self.is_jumping and not self.is_ducking:
            self.is_ducking = True
            self.duck_timer = 45 # Frames to stay ducked

    def move_left(self):
        if self.lane > 0:
            self.lane -= 1
            self.target_x = LANES[self.lane]

    def move_right(self):
        if self.lane < 2:
            self.lane += 1
            self.target_x = LANES[self.lane]
            
    def get_bounds(self):
        # Returns (min_x, max_x, min_y, max_y, min_z, max_z)
        y_bottom = self.y - 1.0
        y_top = y_bottom + self.height
        return (
            self.x - self.width/2, self.x + self.width/2,
            y_bottom, y_top,
            self.z - self.depth/2, self.z + self.depth/2
        )

class Obstacle:
    def __init__(self, z):
        self.lane = random.randint(0, 2)
        self.x = LANES[self.lane]
        self.z = z
        self.type = random.choice([0, 1]) # 0: Barrier (Jump over), 1: Overhead (Duck under)
        
        self.width = 2.0
        self.depth = 1.0
        
        if self.type == 0:
            self.y_bottom = 0.0
            self.y_top = 1.5
            self.color = (0.8, 0.2, 0.2) # Red
        else:
            self.y_bottom = 1.5
            self.y_top = 3.5
            self.color = (0.9, 0.6, 0.1) # Orange
            
    def update(self, speed):
        self.z += speed # Move towards the camera
        
    def get_bounds(self):
        return (
            self.x - self.width/2, self.x + self.width/2,
            self.y_bottom, self.y_top,
            self.z - self.depth/2, self.z + self.depth/2
        )

def check_collision(b1, b2):
    return (b1[0] <= b2[1] and b1[1] >= b2[0] and
            b1[2] <= b2[3] and b1[3] >= b2[2] and
            b1[4] <= b2[5] and b1[5] >= b2[4])

def draw_cube(x, y, z, w, h, d, color):
    gl.glPushMatrix()
    gl.glTranslatef(x, y, z)
    gl.glScalef(w, h, d)
    gl.glColor3f(*color)
    
    # 8 vertices of a cube
    vertices = [
        [ 0.5,  0.5, -0.5], [ 0.5, -0.5, -0.5], [-0.5, -0.5, -0.5], [-0.5,  0.5, -0.5],
        [ 0.5,  0.5,  0.5], [ 0.5, -0.5,  0.5], [-0.5, -0.5,  0.5], [-0.5,  0.5,  0.5]
    ]
    edges = [
        (0,1),(1,2),(2,3),(3,0),
        (4,5),(5,6),(6,7),(7,4),
        (0,4),(1,5),(2,6),(3,7)
    ]
    surfaces = [
        (0,1,2,3), (3,2,6,7), (7,6,5,4),
        (4,5,1,0), (1,5,6,2), (4,0,3,7)
    ]
    
    # Draw solid faces
    gl.glBegin(gl.GL_QUADS)
    for surface in surfaces:
        for vertex in surface:
            gl.glVertex3fv(vertices[vertex])
    gl.glEnd()
    
    # Draw wireframe outlines
    gl.glColor3f(0.1, 0.1, 0.1)
    gl.glLineWidth(2.0)
    gl.glBegin(gl.GL_LINES)
    for edge in edges:
        for vertex in edge:
            gl.glVertex3fv(vertices[vertex])
    gl.glEnd()
    
    gl.glPopMatrix()

def main():
    pygame.init()
    display = (WIDTH, HEIGHT)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("2.5D Subway Surfers Clone")

    # Setup OpenGL
    gl.glEnable(gl.GL_DEPTH_TEST)
    glu.gluPerspective(60, (display[0]/display[1]), 0.1, 100.0)
    
    # Position the camera slightly above and looking slightly down
    gl.glTranslatef(0.0, -3.0, -2.0)
    gl.glRotatef(15, 1, 0, 0)
    
    player = Player()
    obstacles = []
    
    # Initial spawning of obstacles
    for i in range(10):
        obstacles.append(Obstacle(-30 - i * 15))
        
    clock = pygame.time.Clock()
    score = 0
    game_over = False
    current_speed = START_SPEED

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if game_over:
                    if event.key == pygame.K_SPACE:
                        # Reset game
                        player = Player()
                        obstacles = [Obstacle(-30 - i * 15) for i in range(10)]
                        score = 0
                        current_speed = START_SPEED
                        game_over = False
                else:
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        player.move_left()
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        player.move_right()
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        player.jump()
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        player.duck()
                        
        if not game_over:
            player.update()
            
            # Update obstacles
            for obs in obstacles:
                obs.update(current_speed)
                
            # Recycle obstacles that have passed the camera
            if obstacles[0].z > 5.0:
                obstacles.pop(0)
                last_z = obstacles[-1].z
                distance = max(12, 25 - (current_speed * 10))
                obstacles.append(Obstacle(last_z - distance - random.random()*5))
                score += 10
                
            # Check collisions
            pb = player.get_bounds()
            for obs in obstacles:
                if check_collision(pb, obs.get_bounds()):
                    game_over = True
                    break
            
            # Increase difficulty gradually
            if current_speed < 1.0:
                current_speed += 0.0001
                
        # Rendering
        gl.glClearColor(0.4, 0.7, 0.9, 1.0) # Sky blue
        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        
        # Draw Ground (3 Lanes)
        gl.glBegin(gl.GL_QUADS)
        # Left lane
        gl.glColor3f(0.3, 0.3, 0.3)
        gl.glVertex3f(-LANE_WIDTH - 1.5, 0, -100)
        gl.glVertex3f(-LANE_WIDTH + 1.5, 0, -100)
        gl.glVertex3f(-LANE_WIDTH + 1.5, 0, 10)
        gl.glVertex3f(-LANE_WIDTH - 1.5, 0, 10)
        # Mid lane
        gl.glColor3f(0.4, 0.4, 0.4)
        gl.glVertex3f(-1.5, 0, -100)
        gl.glVertex3f(1.5, 0, -100)
        gl.glVertex3f(1.5, 0, 10)
        gl.glVertex3f(-1.5, 0, 10)
        # Right lane
        gl.glColor3f(0.3, 0.3, 0.3)
        gl.glVertex3f(LANE_WIDTH - 1.5, 0, -100)
        gl.glVertex3f(LANE_WIDTH + 1.5, 0, -100)
        gl.glVertex3f(LANE_WIDTH + 1.5, 0, 10)
        gl.glVertex3f(LANE_WIDTH - 1.5, 0, 10)
        gl.glEnd()
        
        # Draw Player
        player_y_center = (player.y - 1.0) + player.height / 2
        draw_cube(player.x, player_y_center, player.z, player.width, player.height, player.depth, (0.2, 0.8, 0.2)) # Green
        
        # Draw Obstacles
        for obs in obstacles:
            obs_y_center = (obs.y_top + obs.y_bottom) / 2
            obs_height = obs.y_top - obs.y_bottom
            draw_cube(obs.x, obs_y_center, obs.z, obs.width, obs_height, obs.depth, obs.color)
            
        # Update Window Title with Score
        title = f"2.5D Subway Surfers Clone | Score: {score}"
        if game_over:
            title += " | GAME OVER ! Press SPACE to restart."
        pygame.display.set_caption(title)
        
        pygame.display.flip()
        clock.tick(60)

if __name__ == '__main__':
    main()
